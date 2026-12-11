# Gate tests — esy_clinic 19.0.4.0.0 (stage 2: visits, prescriptions,
# follow-ups, clinical privacy)
from datetime import datetime, time, timedelta

from odoo.exceptions import AccessError

Patient = env['esy.clinic.patient']
Doctor = env['esy.clinic.doctor']
Appt = env['esy.clinic.appointment']
Visit = env['esy.clinic.visit']
Rx = env['esy.clinic.prescription']
Line = env['esy.clinic.prescription.line']
Med = env['esy.clinic.medicine']

fails = []


def check(label, cond):
    print(('PASS' if cond else 'FAIL'), '-', label)
    if not cond:
        fails.append(label)


today = datetime.today().date()
pat = Patient.create({'name': 'Gate S2 Patient', 'phone': '771111111',
                      'birth_date': '1990-01-01', 'gender': 'female',
                      'allergies': 'بنسلين', 'chronic_diseases': 'سكري'})
doc = Doctor.create({'name': 'Dr S2', 'specialty': 'باطنية'})

# --- visit opened from an appointment completes it -----------------------
start = datetime.combine(today + timedelta(days=1), time(10, 0))
appt = Appt.create({'patient_id': pat.id, 'doctor_id': doc.id,
                    'date_start': start, 'duration': 0.5})
appt.action_arrive()
res = appt.action_open_visit()
visit = Visit.browse(res['res_id'])
check('visit created from appointment', bool(visit))
check('visit inherits patient/doctor',
      visit.patient_id == pat and visit.doctor_id == doc)
check('appointment completed by visit creation', appt.state == 'done')
check('visit ref sequence V-', bool(visit.ref) and visit.ref.startswith('V-'))
res2 = appt.action_open_visit()
check('open visit again returns same visit', res2['res_id'] == visit.id)

# --- prescription + medicine list + PDF ----------------------------------
med = Med.create({'name': 'باراسيتامول 500'})
rx = Rx.create({'visit_id': visit.id, 'date': today})
Line.create({'prescription_id': rx.id, 'medicine_id': med.id,
             'dose': 'قرص واحد', 'frequency': 'ثلاث مرات يوميًا',
             'duration': '5 أيام'})
check('prescription inherits patient/doctor',
      rx.patient_id == pat and rx.doctor_id == doc)
med.invalidate_recordset()
check('medicine use count', med.line_count == 1)
report = env['ir.actions.report'].search(
    [('report_name', '=', 'esy_clinic.report_prescription')], limit=1)
check('prescription report exists', bool(report))
if report:
    pdf, _fmt = report._render_qweb_pdf(
        'esy_clinic.report_prescription', [rx.id])
    check('prescription PDF renders', bool(pdf) and pdf[:4] == b'%PDF')

# --- follow-up loop: planned date, recall list, booking, inheritance -----
visit.write({'complaint': 'ألم', 'diagnosis': 'التهاب',
             'followup_date': today - timedelta(days=1)})
visit.action_done()
recall_domain = [('followup_date', '!=', False),
                 ('followup_date', '<=', today),
                 ('followup_satisfied', '=', False),
                 ('state', '=', 'done')]
check('due follow-up appears in recall list',
      visit in Visit.search(recall_domain))
res3 = visit.action_book_followup()
fappt = Appt.browse(res3['res_id'])
check('follow-up appointment booked with link',
      fappt.followup_for_visit_id == visit)
res4 = fappt.action_open_visit()
fvisit = Visit.browse(res4['res_id'])
check('follow-up visit inherits type + origin',
      fvisit.visit_type == 'followup' and fvisit.origin_visit_id == visit)
visit.invalidate_recordset()
check('origin visit marked satisfied',
      visit.followup_satisfied is True)
check('satisfied follow-up leaves recall list',
      visit not in Visit.search(recall_domain))

# --- direct follow-up (patient walks in) ----------------------------------
v2 = Visit.create({'patient_id': pat.id, 'doctor_id': doc.id,
                   'complaint': 'كشف أول'})
v2.action_done()
res5 = v2.action_create_followup_visit()
fv2 = Visit.browse(res5['res_id'])
check('direct follow-up visit created',
      fv2.visit_type == 'followup' and fv2.origin_visit_id == v2)

# --- patient record: counts + medical fields -------------------------------
pat.invalidate_recordset()
check('patient visit_count', pat.visit_count == 4)
check('patient medical fields stored',
      pat.allergies == 'بنسلين' and pat.chronic_diseases == 'سكري')

# --- clinical privacy -------------------------------------------------------
rec_group = env.ref('esy_clinic.group_esy_clinic_receptionist')
doc_group = env.ref('esy_clinic.group_esy_clinic_doctor')
rec_user = env['res.users'].create({
    'name': 'Gate Reception', 'login': 'gate_reception',
    'group_ids': [(6, 0, [rec_group.id, env.ref('base.group_user').id])]})
doc_user = env['res.users'].create({
    'name': 'Gate Doctor', 'login': 'gate_doctor',
    'group_ids': [(6, 0, [doc_group.id, env.ref('base.group_user').id])]})

visit_as_rec = Visit.with_user(rec_user)
check('receptionist cannot see diagnosis field',
      'diagnosis' not in visit_as_rec.fields_get())
check('receptionist cannot see notes field',
      'notes' not in visit_as_rec.fields_get())
check('receptionist still sees complaint',
      'complaint' in visit_as_rec.fields_get())
try:
    Rx.with_user(rec_user).search([], limit=1)
    check('receptionist blocked from prescriptions', False)
except AccessError:
    check('receptionist blocked from prescriptions', True)
visit_as_doc = Visit.with_user(doc_user)
check('doctor sees diagnosis field',
      'diagnosis' in visit_as_doc.fields_get())
try:
    Rx.with_user(doc_user).search([], limit=1)
    check('doctor can read prescriptions', True)
except AccessError:
    check('doctor can read prescriptions', False)
pat_as_rec = Patient.with_user(rec_user)
check('receptionist cannot see allergies field',
      'allergies' not in pat_as_rec.fields_get())

# --- actions exist -----------------------------------------------------------
for xmlid in ('action_esy_clinic_visit', 'action_esy_clinic_followup_due',
              'action_esy_clinic_prescription', 'action_esy_clinic_medicine'):
    check('action %s exists' % xmlid,
          bool(env.ref('esy_clinic.' + xmlid, raise_if_not_found=False)))

env.cr.rollback()
print('RESULT:', 'ALL PASS' if not fails else 'FAILURES: %s' % fails)
