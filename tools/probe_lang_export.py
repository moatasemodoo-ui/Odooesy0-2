try:
    M = env['base.language.export']
    print('MODEL OK')
    print('FIELDS:', sorted(M._fields.keys()))
    lang_field = M._fields.get('lang')
    sel = lang_field.selection
    if callable(sel):
        sel = sel(M)
    print('LANG SELECTION:', sel)
except Exception as e:
    print('PROBE FAIL:', type(e).__name__, str(e)[:200])
env.cr.rollback()
