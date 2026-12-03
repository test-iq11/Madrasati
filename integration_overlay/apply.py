"""Apply receiver integration to the pinned 1.4.6 Flutter archive.
Fail on anchor drift before modifying any source. Do not alter school data.
"""
from pathlib import Path
import sys, re
root=Path(sys.argv[1]).resolve()
here=Path(__file__).resolve().parent
pending={}
def read(path):
    return pending.get(path,(root/path).read_text(encoding='utf-8'))
def replace(path, old, new):
    s=read(path)
    if s.count(old)!=1:
        raise SystemExit(f'Integration anchor mismatch: {path}: {old[:120]} ({s.count(old)})')
    pending[path]=s.replace(old,new,1)
def imp(path):
    # Dart part files inherit imports from their owning library.
    # Adding an import to a part is invalid Dart. Resolve the relative owner.
    source=read(path)
    part=re.match(r"\s*part of\s+['\"]([^'\"]+)['\"]\s*;",source)
    if part:
        owner=(root/Path(path).parent/part.group(1)).resolve()
        owner_path=owner.relative_to(root).as_posix()
        if owner_path==path:raise SystemExit(f'Invalid self-owned Dart part: {path}')
        imp(owner_path)
        return
    a="import 'package:madrasati_cards/studio_runtime.dart';"
    if a in source:return
    replace(path,"import 'package:flutter/material.dart';","import 'package:flutter/material.dart';\n"+a)
def expr(path, prefix, id):
    imp(path)
    rows=[l for l in read(path).splitlines() if l.lstrip().startswith(prefix)]
    if len(rows)!=1 or not rows[0].endswith(';') or '=>' not in rows[0]:
        raise SystemExit(f'Integration expression mismatch: {path}: {prefix}')
    old=rows[0]
    i=old.index('=>')+2
    replace(path,old,old[:i]+'StudioElement(id:'+id+',child:'+old[i:-1]+');')
# Parse and retain visual native overrides in the same validated document.
p='lib/admin_design.dart';imp(p)
replace(p,'this.customPages=const {}]);','this.customPages=const {},this.elementAppearance=const {}]);')
replace(p,'final Map<String,dynamic> sections,customPages;','final Map<String,dynamic> sections,customPages,elementAppearance;')
replace(p,"Map<String,dynamic>.from(d['customPages'] as Map? ?? {}));","Map<String,dynamic>.from(d['customPages'] as Map? ?? {}),StudioRuntime.read(d['elementAppearance']));")
p='lib/design_contract.dart'
replace(p,"import 'custom_page_contract.dart';","import 'custom_page_contract.dart';\nimport 'package:madrasati_cards/studio_runtime.dart';")
replace(p,'    migrateLegacy(d);','    migrateLegacy(d);\n    StudioRuntime.read(d[\'elementAppearance\']);')
# Scope above the outer Navigator, including dialogs and all embedded apps.
p='lib/main.dart';imp(p)
replace(p,'        child: Stack(children: [\n          child!,','        child: StudioScope(styles:_remoteDesign?.elementAppearance??const {},child:Stack(children: [\n          child!,')
replace(p,'        ]),\n      );\n    },\n    home: widget.recoveryRequired','        ])),\n      );\n    },\n    home: widget.recoveryRequired')
# Questions: exact Manager IDs for common native fields, buttons, tool cards.
p='lib/asilati/ui.dart'
for n,k in [('field','field'),('choice','choice'),('action','action')]:
    expr(p,'Widget '+n+'(',f"StudioRuntime.roleId('questions','{k}',label)")
p='lib/asilati/main.dart'
expr(p,'Widget workCard(', "'native/questions/tool/'+m.key")
p='lib/asilati/editor_widgets.dart'
expr(p,'Widget chip(String label,VoidCallback tap,',"StudioRuntime.roleId('questions','format',label)")
p='lib/asilati/inline_editor.dart'
expr(p,'Widget chip(String label,VoidCallback tap)',"StudioRuntime.roleId('questions','inlineFormat',label)")
# Lists: original controllers and validation stay inside their original widgets.
p='lib/qawaemi/main.dart';imp(p)
rows=[l for l in read(p).splitlines() if l.lstrip().startswith('Widget field(String key,String label,')]
if len(rows)!=1:raise SystemExit('Lists field missing')
old=rows[0];start=old.index('return Padding(')+len('return ')
if not old.endswith(';}\n') and not old.endswith(';}'):raise SystemExit('Lists field closing mismatch')
replace(p,old,old[:start]+"StudioElement(id:'native/lists/field/'+key,child:"+old[start:-2]+');}')
expr(p,'Widget select(String key,String label,',"'native/lists/select/'+key")
p='lib/qawaemi/choice_sheet.dart'
expr(p,'Widget text(String key,String label,',"StudioRuntime.roleId('lists','assignmentField',key)")
# Teacher center: preserve original real callback and action argument.
p='lib/teacher_hub.dart';imp(p)
replace(p,'_action(context,FunctionConfig(widget.design).label(e.$1,e.$2),e.$3,e.$4,e.$5),',
        "StudioElement(id:'native/schoolTools/'+e.$1,child:_action(context,FunctionConfig(widget.design).label(e.$1,e.$2),e.$3,e.$4,e.$5)),")
replace(p,"FilledButton.icon(onPressed: _addTask, icon: const Icon(Icons.add, size: 17),\n            label: const Text('مهمة جديدة')),",
        "StudioElement(id:'native/schoolTools/addTask',child:FilledButton.icon(onPressed: _addTask, icon: const Icon(Icons.add, size: 17),\n            label: const Text('مهمة جديدة'))),")
# Exact shared runtime and tests.
pending['modules/card_settings/lib/studio_runtime.dart']=(here/'studio_runtime.dart').read_text(encoding='utf-8')
pending['test/studio_receiver_test.dart']=(here/'studio_receiver_test.dart').read_text(encoding='utf-8')
for path,data in pending.items():
    dest=root/path
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(data,encoding='utf-8')
print('Applied verified receiver integration to',len(pending),'files')
