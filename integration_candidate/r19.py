from pathlib import Path
import sys
root=Path(sys.argv[1])
def edit(path, old, new, expected=1):
    p=root/path
    text=p.read_text(encoding='utf-8')
    assert text.count(old)==expected, (path,old,text.count(old))
    p.write_text(text.replace(old,new),encoding='utf-8')
# A malformed imported JSON field must reach the validator, not fail while
# constructing a strongly typed Dart literal in the test fixture.
edit('test/unified_design_settings_test.dart', "'button':{'background':'#112233'}", "'button':<String,dynamic>{'background':'#112233'}")
# Keep all assertions, use the same JSON map type used by the real import.
edit('test/shared_module_settings_test.dart', "as Map).addAll({'subject':", "as Map<String,dynamic>).addAll(<String,dynamic>{'subject':",2)
# Avoid the same inference trap in the next (design-contract) gate.
edit('test/design_contract_test.dart', "final c=(data['cards'] as List).first;c.addAll({", "final c=(data['cards'] as List).first as Map<String,dynamic>;c.addAll(<String,dynamic>{")
edit('test/design_contract_test.dart', "'sections':{'library':{'columns':2,'shape':'square','cards':[]}}", "'sections':<String,dynamic>{'library':<String,dynamic>{'columns':2,'shape':'square','cards':<Map<String,dynamic>>[]}}")
# Retain a flexible collection so the deliberately invalid card can reach
# the validator; a dynamic List literal cannot be assigned to List<Map>.
edit('test/design_contract_test.dart', "'cards':<Map<String,dynamic>>[]", "'cards':<dynamic>[]")
edit('test/design_contract_test.dart', "(data['cards'] as List).add({'id':'draft'", "(data['cards'] as List).add(<String,dynamic>{'id':'draft'")
print('R19 fixture corrections applied; all original assertions retained.')
