mod = env['ir.module.module'].search([('name', '=', 'esy_clinic')])
print('MODULE:', mod.state, mod.installed_version)
patients = env['esy.clinic.patient'].search([])
print('PATIENTS:', [(p.name, p.file_no) for p in patients])
print('DOCTORS:', env['esy.clinic.doctor'].search_count([]))
print('APPOINTMENTS:', env['esy.clinic.appointment'].search_count([]))
for xmlid in ('menu_esy_clinic_today', 'menu_esy_clinic_my_queue',
              'menu_esy_clinic_schedule', 'menu_esy_clinic_leave'):
    print('MENU', xmlid, bool(env.ref('esy_clinic.' + xmlid,
                                      raise_if_not_found=False)))
rep = env['ir.actions.report'].search(
    [('report_name', '=', 'esy_clinic.report_queue_ticket')], limit=1)
print('REPORT:', bool(rep))
env.cr.rollback()
