# Gate tests — esy_clinic 19.0.5.0.0 (stage 3: services, partner
# link, invoicing, one-step cashier, payments, settings, reports)
# Gate DB is installed with l10n_generic_coa so a chart of accounts,
# sales journal and cash journal exist.
from datetime import datetime, time, timedelta

from odoo.exceptions import UserError

Patient = env['esy.clinic.patient']
Doctor = env['esy.clinic.doctor']
Appt = env['esy.clinic.appointment']
Visit = env['esy.clinic.visit']
Line = env['esy.clinic.visit.line']
Service = env['esy.clinic.service']
Move = env['account.move']
Payment = env['account.payment']
Param = env['ir.config_parameter'].sudo()

fails = []


def check(label, cond):
    print(('PASS' if cond else 'FAIL'), '-', label)
    if not cond:
        fails.append(label)


today = datetime.today().date()

# The gate CoA (generic template) defines no cash journal; create one
# so the cashier's cash-first preference is exercised for real.
cash_account = env['account.account'].search(
    [('account_type', '=', 'asset_cash')], limit=1)
env['account.journal'].create({
    'name': 'Gate Cash', 'type': 'cash', 'code': 'GCSH',
    'default_account_id': cash_account.id,
    'company_id': env.company.id,
})

# --- services create their accounting products ----------------------------
svc_first = Service.create({'name': 'كشف عام', 'kind': 'first',
                            'price': 3000})
check('service auto-creates product',
      bool(svc_first.product_id)
      and svc_first.product_id.type == 'service'
      and svc_first.product_id.list_price == 3000)
svc_first.write({'price': 3500})
check('price syncs to product', svc_first.product_id.list_price == 3500)
svc_first.write({'price': 3000})
svc_follow = Service.create({'name': 'مراجعة عامة', 'kind': 'followup',
                             'price': 1500})
svc_extra = Service.create({'name': 'حقنة', 'kind': 'other',
                            'price': 500})

doc = Doctor.create({'name': 'Dr S3', 'specialty': 'عام'})
svc_doc = Service.create({'name': 'كشف د. س٣', 'kind': 'first',
                          'price': 4000, 'doctor_id': doc.id})
pat = Patient.create({'name': 'Gate S3 Patient', 'phone': '772222222'})
check('patient auto-creates customer partner',
      bool(pat.partner_id) and pat.partner_id.customer_rank >= 1)
doc2 = Doctor.create({'name': 'Dr S3 Other', 'specialty': 'عام'})

# --- default line seeding: doctor-specific beats generic ------------------
v_doc = Visit.create({'patient_id': pat.id, 'doctor_id': doc.id})
check('doctor-specific default service seeded',
      len(v_doc.line_ids) == 1
      and v_doc.line_ids[0].service_id == svc_doc
      and v_doc.amount_total == 4000)
v_gen = Visit.create({'patient_id': pat.id, 'doctor_id': doc2.id})
check('generic default service seeded',
      len(v_gen.line_ids) == 1
      and v_gen.line_ids[0].service_id == svc_first
      and v_gen.amount_total == 3000)

# --- invoicing requires a completed visit ---------------------------------
try:
    v_gen.action_create_invoice()
    check('invoice from draft visit blocked', False)
except UserError:
    check('invoice from draft visit blocked', True)

# --- multi-line totals + manager discount ---------------------------------
Line.create({'visit_id': v_gen.id, 'service_id': svc_extra.id,
             'quantity': 2})
check('multi-line subtotal', v_gen.amount_subtotal == 4000)
v_gen.write({'discount_percent': 10})
check('discount applies to total', v_gen.amount_total == 3600)
v_gen.action_done()
res = v_gen.action_create_invoice()
move = Move.browse(res['res_id'])
check('invoice is draft customer invoice',
      move.move_type == 'out_invoice' and move.state == 'draft')
check('invoice partner is patient partner',
      move.partner_id == pat.partner_id)
check('invoice linked to visit + origin',
      move.esy_clinic_visit_id == v_gen
      and move.invoice_origin == v_gen.ref)
check('invoice total honors line discount (pre-tax)',
      abs(move.amount_untaxed - 3600) < 0.01)
check('invoice lines carry products',
      all(l.product_id for l in move.invoice_line_ids))

# --- one-step cashier: post + full payment --------------------------------
v_doc.action_done()
res2 = v_doc.action_cashier_collect()
move2 = Move.browse(res2['res_id'])
check('cashier posts the invoice', move2.state == 'posted')
check('cashier collects in full',
      move2.payment_state == 'paid' and move2.amount_residual == 0)
v_doc.invalidate_recordset()
check('visit paid/residual reflect invoice',
      abs(v_doc.amount_paid - move2.amount_total) < 0.01
      and v_doc.amount_residual == 0)
pays = Payment.search([('esy_clinic_visit_id', '=', v_doc.id)])
check('payment tagged with visit + cash journal',
      len(pays) == 1 and pays.journal_id.type == 'cash')

# --- draft mode: collect stops at the draft --------------------------------
Param.set_param('esy_clinic.invoice_mode', 'draft')
v3 = Visit.create({'patient_id': pat.id, 'doctor_id': doc2.id})
v3.action_done()
res3 = v3.action_cashier_collect()
move3 = Move.browse(res3['res_id'])
check('draft mode leaves invoice draft, unpaid',
      move3.state == 'draft'
      and not Payment.search([('esy_clinic_visit_id', '=', v3.id)]))
Param.set_param('esy_clinic.invoice_mode', 'one_step')

# --- partial payment leaves a due balance ----------------------------------
move3.action_post()
half = move3.amount_total / 2.0
wiz = env['account.payment.register'].with_context(
    active_model='account.move', active_ids=move3.ids).create({
        'journal_id': pays.journal_id.id,
        'amount': half,
        'payment_difference_handling': 'open',
    })
wiz.action_create_payments()
move3.invalidate_recordset()
v3.invalidate_recordset()
check('partial payment leaves residual',
      abs(move3.amount_residual - half) < 0.01)
check('visit residual matches', abs(v3.amount_residual - half) < 0.01)
pat.invalidate_recordset()
check('patient amount_due matches', abs(pat.amount_due - half) < 0.01)
check('due-balance search finds the patient',
      pat in Patient.search([('amount_due', '>', 0)]))

# --- collect at arrival ------------------------------------------------------
Param.set_param('esy_clinic.collect_at_arrival', 'True')
appt = Appt.create({'patient_id': pat.id, 'doctor_id': doc2.id,
                    'date_start': datetime.combine(
                        today + timedelta(days=2), time(11, 0)),
                    'duration': 0.5})
check('collect flag computed on appointment',
      appt.collect_at_arrival is True)
res4 = appt.action_arrive_and_collect()
move4 = Move.browse(res4['res_id'])
check('arrival collection posts + pays',
      move4.state == 'posted' and move4.payment_state == 'paid')
check('arrival collection completes appointment', appt.state == 'done')
Param.set_param('esy_clinic.collect_at_arrival', 'False')

# --- receptionist carries the billing group ---------------------------------
rec_user = env['res.users'].create({
    'name': 'Gate S3 Reception', 'login': 'gate_s3_reception',
    'group_ids': [(6, 0, [
        env.ref('esy_clinic.group_esy_clinic_receptionist').id,
        env.ref('base.group_user').id])]})
check('receptionist implied billing group',
      rec_user.has_group('account.group_account_invoice'))

# --- report + settings actions exist -----------------------------------------
for xmlid in ('action_esy_clinic_service', 'action_esy_clinic_settings',
              'action_esy_clinic_report_revenue',
              'action_esy_clinic_report_collections',
              'action_esy_clinic_report_balances',
              'action_esy_clinic_report_appointments'):
    check('action %s exists' % xmlid,
          bool(env.ref('esy_clinic.' + xmlid, raise_if_not_found=False)))

env.cr.rollback()
print('RESULT:', 'ALL PASS' if not fails else 'FAILURES: %s' % fails)
