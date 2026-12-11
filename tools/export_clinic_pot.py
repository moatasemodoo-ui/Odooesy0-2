import base64

mod = env['ir.module.module'].search([('name', '=', 'esy_clinic')])
wiz = env['base.language.export'].create({
    'lang': '__new__',
    'format': 'po',
    'modules': [(6, 0, mod.ids)],
})
wiz.act_getfile()
b64 = base64.b64encode(base64.b64decode(wiz.data)).decode()
print('POT-BEGIN')
for i in range(0, len(b64), 1000):
    print('POTCHUNK:' + b64[i:i + 1000])
print('POT-END')
env.cr.rollback()
