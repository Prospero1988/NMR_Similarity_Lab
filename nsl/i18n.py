"""PL/EN presentation; stored scientific identifiers are language-independent."""
from ._catalog import PL,LEGACY_EN
_code='pl'
def language():return _code
def set_language(code):
    global _code
    _code=code if code in ('pl','en') else 'pl'
def translate(source,code,**values):
    canonical=LEGACY_EN.get(source,source)
    text=PL.get(canonical,canonical) if code=='pl' else canonical
    return text.format(**values) if values else text
def tr(source,polish=None,**values):
    if polish is not None:return polish if language()=='pl' else source
    return translate(source,language(),**values)
def message(value):return tr(str(value))
