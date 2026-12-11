# Gate tests — esy_clinic 19.0.6.0.0 (stage 4: WhatsApp reminder
# logic with a stubbed transport, public booking, hub entries, cron)
# flousflow_whatsapp is NOT installed in the gate DB: the real
# transport must degrade silently, and the reminder/booking logic
# is proven by replacing _wa_send with a recorder.
from datetime import datetime, time, timedelta

from odoo.exceptions import UserError, ValidationError

Patient = env['esy.clinic.patient']
Doctor = env['esy.clinic.doctor']
Appt = env['esy.clinic.appointment']
Param = env['ir.config_parameter'].sudo()

fails = []


def check(label, cond):
    print(('PASS' if cond else 'FAIL'), '-', label)
    if not cond:
        fails.append(label)


today = datetime.today().date()
now = datetime.now()

doc = Doctor.create({'name': 'Dr S4', 'specialty': 'عام'})
doc_b = Doctor.create({'name': 'Dr S4 B', 'specialty': 'عام'})
pat = Patient.create({'name': 'Gate S4 Patient', 'phone': '773333333'})

# --- transport absent: real _wa_send degrades, cron never raises ----------
probe = Appt.create({'patient_id': pat.id, 'doctor_id': doc_b.id,
                     'date_start': now + timedelta(hours=24, minutes=30),
                     'duration': 0.5})
check('no-WA transport returns False, sets no flag',
      probe._wa_send('x', 'gate-probe-key') is False
      and probe.wa_confirmation_sent is False)
check('cron runs clean without WhatsApp module',
      Appt._cron_send_reminders() is True)

# --- stub the transport: reminder logic ------------------------------------
sent = []
ApptClass = type(Appt)


def recorder(self, body, key):
    sent.append((self.id, key))
    return True


original_send = ApptClass._wa_send
ApptClass._wa_send = recorder
try:
    # confirmation on create (future booking)
    a1 = Appt.create({'patient_id': pat.id, 'doctor_id': doc.id,
                      'date_start': now + timedelta(days=5),
                      'duration': 0.5})
    check('confirmation sent on future booking',
          a1.wa_confirmation_sent is True
          and any(k == 'esy-clinic-confirm-%s' % a1.id for _, k in sent))
    # past appointment: no confirmation
    before = len(sent)
    Appt.create({'patient_id': pat.id, 'doctor_id': doc.id,
                 'date_start': now - timedelta(days=2), 'duration': 0.5})
    check('no confirmation for a past appointment', len(sent) == before)
    # 24h window
    a2 = Appt.create({'patient_id': pat.id, 'doctor_id': doc.id,
                      'date_start': now + timedelta(hours=24, minutes=15),
                      'duration': 0.5})
    sent.clear()
    Appt._cron_send_reminders()
    check('24h reminder sent inside the window',
          a2.wa_reminder_24h_sent is True
          and any('remind-24h' in k for _, k in sent))
    sent.clear()
    Appt._cron_send_reminders()
    check('24h reminder not repeated', len(sent) == 0)
    # second reminder: morning-of (default setting)
    a3 = Appt.create({'patient_id': pat.id, 'doctor_id': doc.id,
                      'date_start': datetime.combine(
                          today, time(23, 30)), 'duration': 0.5})
    sent.clear()
    Appt._cron_send_reminders()
    local_now = datetime.utcnow() + timedelta(hours=3)
    expected_morning = (
        local_now.hour >= 6
        and a3.date_day == local_now.date()
        and a3.date_start > datetime.utcnow())
    check('morning second reminder follows its rule',
          a3.wa_reminder_second_sent == expected_morning)
    # second reminder: 3 days mode
    Param.set_param('esy_clinic.reminder_second', '3days')
    a4 = Appt.create({'patient_id': pat.id, 'doctor_id': doc.id,
                      'date_start': now + timedelta(hours=72, minutes=10),
                      'duration': 0.5})
    sent.clear()
    Appt._cron_send_reminders()
    check('3-days second reminder sent in its window',
          a4.wa_reminder_second_sent is True
          and any('remind-3days' in k for _, k in sent))
    # off mode: nothing more
    Param.set_param('esy_clinic.reminder_second', 'off')
    a5 = Appt.create({'patient_id': pat.id, 'doctor_id': doc.id,
                      'date_start': now + timedelta(hours=96),
                      'duration': 0.5})
    sent.clear()
    Appt._cron_send_reminders()
    check('off mode sends no second reminder',
          a5.wa_reminder_second_sent is False)
    Param.set_param('esy_clinic.reminder_second', 'morning')
    # master switch off: no confirmation
    Param.set_param('esy_clinic.whatsapp_reminders', 'False')
    before = len(sent)
    a6 = Appt.create({'patient_id': pat.id, 'doctor_id': doc.id,
                      'date_start': now + timedelta(hours=49),
                      'duration': 0.5})
    check('master switch off blocks confirmation',
          a6.wa_confirmation_sent is False and len(sent) == before)
    Param.set_param('esy_clinic.whatsapp_reminders', 'True')
finally:
    ApptClass._wa_send = original_send

# --- public booking ---------------------------------------------------------
book_day = (today + timedelta(days=7)).isoformat()
appt_pub = Appt.book_public('Public Booker', '774444444', doc.id,
                            book_day, '10:00', 'ألم أسنان')
check('public booking creates appointment + patient',
      bool(appt_pub) and appt_pub.patient_id.phone == '774444444'
      and appt_pub.booking_note == 'ألم أسنان')
check('public booking stored at UTC = local - 3h',
      appt_pub.date_start == datetime.combine(
          today + timedelta(days=7), time(7, 0)))
again = None
try:
    again = Appt.book_public('Public Booker', '774444444', doc.id,
                             book_day, '12:00')
    check('duplicate same-day booking rejected', False)
except UserError:
    check('duplicate same-day booking rejected', True)
try:
    Appt.book_public('Public Booker', '774444444', doc.id,
                     (today - timedelta(days=1)).isoformat(), '10:00')
    check('past-date booking rejected', False)
except UserError:
    check('past-date booking rejected', True)
try:
    Appt.book_public('X', '123', doc.id, book_day, '10:00')
    check('short name/phone rejected', False)
except UserError:
    check('short name/phone rejected', True)

# --- reports hub entries ------------------------------------------------------
entries = env['esy.report.entry'].search(
    [('sector_id.name', '=', 'العيادات')])
check('hub has the clinic sector + 5 entries', len(entries) == 5)
xmlids = set(entries.mapped('action_xmlid'))
check('hub entries point at clinic actions',
      'esy_clinic.action_esy_clinic_report_revenue' in xmlids
      and 'esy_clinic.action_esy_clinic_followup_due' in xmlids)
check('hub entries resolve as available for admin',
      all(e.available for e in entries))

# --- cron record + booking template exist -------------------------------------
cron = env.ref('esy_clinic.cron_clinic_reminders',
               raise_if_not_found=False)
check('reminder cron record exists + active',
      bool(cron) and cron.active)
check('booking template exists',
      bool(env.ref('esy_clinic.booking_page', raise_if_not_found=False)))

env.cr.rollback()
print('RESULT:', 'ALL PASS' if not fails else 'FAILURES: %s' % fails)
