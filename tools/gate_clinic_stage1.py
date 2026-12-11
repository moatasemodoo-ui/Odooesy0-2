# Gate tests — esy_clinic 19.0.3.0.0 (stage 1)
# Run inside: odoo shell -d gateclinic
from datetime import datetime, time, timedelta

from odoo.exceptions import ValidationError

Patient = env['esy.clinic.patient']
Doctor = env['esy.clinic.doctor']
Appt = env['esy.clinic.appointment']
Schedule = env['esy.clinic.schedule']
Leave = env['esy.clinic.leave']

fails = []


def check(label, cond):
    print(('PASS' if cond else 'FAIL'), '-', label)
    if not cond:
        fails.append(label)


def expect_block(label, fn):
    try:
        with env.cr.savepoint():
            fn()
    except ValidationError as e:
        print('PASS -', label, '|', str(e)[:60])
        return
    except Exception as e:  # noqa
        print('FAIL -', label, '| wrong exception:', type(e).__name__, str(e)[:80])
        fails.append(label)
        return
    print('FAIL -', label, '| no error raised')
    fails.append(label)


# --- patients: sequence, age -------------------------------------------
p1 = Patient.create({'name': 'Gate Patient One', 'phone': '770000001',
                     'birth_date': '2000-06-15', 'gender': 'male'})
p2 = Patient.create({'name': 'Gate Patient Two', 'phone': '770000002'})
check('file_no sequence CL-0001/CL-0002',
      p1.file_no and p1.file_no.startswith('CL-') and p2.file_no > p1.file_no)
today = datetime.today().date()
expected_age = today.year - 2000 - ((today.month, today.day) < (6, 15))
check('age computed', p1.age == expected_age)

# --- doctors -------------------------------------------------------------
d_free = Doctor.create({'name': 'Dr Free', 'specialty': 'General'})
d_sch = Doctor.create({'name': 'Dr Sched', 'specialty': 'Dental',
                       'default_duration': 1.0})

# doctor without schedule: unrestricted + default duration not forced (0.5 base)
base = datetime.combine(today + timedelta(days=7), time(10, 0))
a_free = Appt.create({'patient_id': p1.id, 'doctor_id': d_free.id,
                      'date_start': base, 'duration': 0.5})
check('no-schedule doctor unrestricted', a_free.id is not False)

# scheduled doctor: weekday of `base`, period 08:00-12:00 local.
# date_start is stored UTC; the constraint converts to the user tz.
from pytz import timezone as tz_, utc as utc_
tzname = env.user.tz or 'UTC'
tzobj = tz_(tzname)
local_dt = tzobj.localize(datetime.combine(today + timedelta(days=7), time(9, 0)))
utc_dt = local_dt.astimezone(utc_).replace(tzinfo=None)
Schedule.create({'doctor_id': d_sch.id, 'weekday': str(local_dt.weekday()),
                 'hour_from': 8.0, 'hour_to': 12.0})

a_in = Appt.create({'patient_id': p1.id, 'doctor_id': d_sch.id,
                    'date_start': utc_dt})
check('inside schedule accepted + doctor default duration 1.0',
      a_in.id is not False and abs(a_in.duration - 1.0) < 1e-9)

local_out = tzobj.localize(datetime.combine(today + timedelta(days=7), time(15, 0)))
utc_out = local_out.astimezone(utc_).replace(tzinfo=None)
expect_block('outside schedule rejected', lambda: Appt.create({
    'patient_id': p2.id, 'doctor_id': d_sch.id, 'date_start': utc_out,
    'duration': 0.5}))

# weekday without a period is a non-working day
other_day = today + timedelta(days=8)
while other_day.weekday() == local_dt.weekday():
    other_day += timedelta(days=1)
local_off = tzobj.localize(datetime.combine(other_day, time(9, 0)))
utc_off = local_off.astimezone(utc_).replace(tzinfo=None)
expect_block('weekday without period rejected', lambda: Appt.create({
    'patient_id': p2.id, 'doctor_id': d_sch.id, 'date_start': utc_off,
    'duration': 0.5}))

# --- leave blocks the whole day ------------------------------------------
leave_day = today + timedelta(days=7)
Leave.create({'doctor_id': d_sch.id, 'date_from': leave_day,
              'date_to': leave_day, 'reason': 'Gate leave'})
expect_block('leave day rejected', lambda: Appt.create({
    'patient_id': p2.id, 'doctor_id': d_sch.id,
    'date_start': utc_dt + timedelta(hours=1), 'duration': 0.5}))

# --- queue: walk-ins and arrivals share one daily queue ------------------
now = datetime.now().replace(minute=0, second=0, microsecond=0)
w1 = Appt.create({'patient_id': p1.id, 'doctor_id': d_free.id,
                  'date_start': now, 'duration': 0.5, 'is_walkin': True})
check('walk-in auto-arrived with queue 1',
      w1.state == 'arrived' and w1.queue_no == 1)
w2 = Appt.create({'patient_id': p2.id, 'doctor_id': d_free.id,
                  'date_start': now + timedelta(hours=1), 'duration': 0.5,
                  'is_walkin': True})
check('second walk-in queue 2', w2.queue_no == 2)
b1 = Appt.create({'patient_id': p2.id, 'doctor_id': d_free.id,
                  'date_start': now + timedelta(hours=2), 'duration': 0.5})
check('booked has no queue yet', b1.queue_no == 0)
b1.action_arrive()
check('arrival takes queue 3', b1.state == 'arrived' and b1.queue_no == 3)
b1.action_no_show()
check('no_show keeps its queue number', b1.queue_no == 3)

# --- overlap still enforced ----------------------------------------------
expect_block('overlap still rejected', lambda: Appt.create({
    'patient_id': p1.id, 'doctor_id': d_free.id,
    'date_start': now, 'duration': 0.5}))

# --- queue ticket report renders ------------------------------------------
report = env['ir.actions.report'].search(
    [('report_name', '=', 'esy_clinic.report_queue_ticket')], limit=1)
check('queue ticket report exists', bool(report))
if report:
    pdf, _fmt = report._render_qweb_pdf(
        'esy_clinic.report_queue_ticket', [w1.id])
    check('queue ticket PDF renders', bool(pdf) and pdf[:4] == b'%PDF')

# --- actions/menus exist ---------------------------------------------------
for xmlid in ('action_esy_clinic_appointment_today',
              'action_esy_clinic_my_queue',
              'action_esy_clinic_schedule',
              'action_esy_clinic_leave'):
    check('action %s exists' % xmlid,
          bool(env.ref('esy_clinic.' + xmlid, raise_if_not_found=False)))

env.cr.rollback()
print('RESULT:', 'ALL PASS' if not fails else 'FAILURES: %s' % fails)
