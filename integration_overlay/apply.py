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
    matches=re.findall(r"(?m)^import ['\"]package:(?:flutter/material|material_ui/material_ui)\.dart['\"];$",read(path))
    if len(matches)!=1:raise SystemExit('No unique material import: '+path)
    replace(path,matches[0],matches[0]+"\n"+a)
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
replace(p,"import 'design_contract.dart';","import 'design_contract.dart';\nimport 'package:madrasati_cards/manager_appearance.dart';")
replace(p,'this.customPages=const {}]);','this.customPages=const {},this.elementAppearance=const {},this.appearance=const {}]);')
replace(p,'final Map<String,dynamic> sections,customPages;','final Map<String,dynamic> sections,customPages,elementAppearance,appearance;')
replace(p,"Map<String,dynamic>.from(d['customPages'] as Map? ?? {}));","Map<String,dynamic>.from(d['customPages'] as Map? ?? {}),StudioRuntime.read(d['elementAppearance']),ManagerAppearance.read(d[ManagerAppearance.key]));")
p='lib/design_contract.dart'
replace(p,"import 'custom_page_contract.dart';","import 'custom_page_contract.dart';\nimport 'package:madrasati_cards/studio_runtime.dart';\nimport 'package:madrasati_cards/manager_appearance.dart';")
replace(p,'    migrateLegacy(d);','    migrateLegacy(d);\n    StudioRuntime.read(d[\'elementAppearance\']);\n    ManagerAppearance.read(d[ManagerAppearance.key]);')
# Scope above the outer Navigator, including dialogs and all embedded apps.
p='lib/main.dart';imp(p)
replace(p,'        child: Stack(children: [\n          child!,','        child: StudioScope(styles:_remoteDesign?.elementAppearance??const {},appearance:_remoteDesign?.appearance??const {},child:Stack(children: [\n          child!,')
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
# Sajli: shared search and original profile action.
p='modules/sajli/lib/main.dart';imp(p)
replace(p,"  Widget searchBox() => TextField(","  Widget searchBox() => StudioElement(id:'native/records/search',child:TextField(")
replace(p,"      hintText: 'بحث عن تلميذ',\n    ),\n  );","      hintText: 'بحث عن تلميذ',\n    ),\n  ));")
replace(p,"  }) => IconButton(\n    key: ValueKey('${insideCard ? 'follow-profile' : 'profile'}-${id(s)}'),","  }) => StudioElement(id:insideCard?'native/records/followProfile':'native/records/profile',child:IconButton(\n    key: ValueKey('${insideCard ? 'follow-profile' : 'profile'}-${id(s)}'),")
replace(p,"    onPressed: () => studentProfile(context, s),\n  );","    onPressed: () => studentProfile(context, s),\n  ));")
replace(p,"    return DropdownButtonFormField<T>(\n      key: ValueKey('$title/$value/${items.map((e) => e.key).join('/')}'),","    return StudioElement(id:StudioRuntime.roleId('records','select',title),child:DropdownButtonFormField<T>(\n      key: ValueKey('$title/$value/${items.map((e) => e.key).join('/')}'),")
replace(p,"        if (v != null) onChange(v);\n      },\n    );\n  }","        if (v != null) onChange(v);\n      },\n    ));\n  }")
# Curriculum cards and PDF actions use the Manager's original stable role IDs.
p='modules/library/lib/user/user_library_app.dart';imp(p)
replace(p,"    VoidCallback action,\n  ) => Card(","    VoidCallback action,\n  ) => StudioElement(id:symbol==Icons.download_outlined?'native/library/downloads':'native/library/review',child:Card(")
replace(p,"  );\n\n  Widget _iconTile(IconData symbol","  ));\n\n  Widget _iconTile(IconData symbol")
replace(p,"return _catalogCard(LibraryCatalog.name(stage),'${grades.length} صفوف · $books كتب',","return StudioElement(id:'native/library/stage',child:_catalogCard(LibraryCatalog.name(stage),'${grades.length} صفوف · $books كتب',")
replace(p,"header?null:()=>_go('grades',stageId:id),description:stage['description']?.toString());","header?null:()=>_go('grades',stageId:id),description:stage['description']?.toString()));")
replace(p,"return _catalogCard(LibraryCatalog.name(grade),'${subjects.length} مواد · $books كتب',","return StudioElement(id:'native/library/grade',child:_catalogCard(LibraryCatalog.name(grade),'${subjects.length} مواد · $books كتب',")
replace(p,"_gradeSymbol(grade),_color(grade['color']),()=>_go('subjects',stageId:_stageId,gradeId:id));","_gradeSymbol(grade),_color(grade['color']),()=>_go('subjects',stageId:_stageId,gradeId:id)));")
replace(p,"_catalogCard(LibraryCatalog.name(subject),'${_visibleBooks(subjectId:subject['id'].toString()).length} كتب',","StudioElement(id:'native/library/subject',child:_catalogCard(LibraryCatalog.name(subject),'${_visibleBooks(subjectId:subject['id'].toString()).length} كتب',")
replace(p,"()=>_go('books',stageId:_stageId,gradeId:_gradeId,subjectId:subject['id'].toString()))]),","()=>_go('books',stageId:_stageId,gradeId:_gradeId,subjectId:subject['id'].toString())))]),")
replace(p,"Expanded(child: FilledButton(style: FilledButton.styleFrom(padding: const EdgeInsets.symmetric(horizontal: 4), backgroundColor: const Color(0xff336f9b), minimumSize: const Size(0, 32)), onPressed: () => _read(book), child: const Text('قراءة', style: TextStyle(fontSize: 11))))","Expanded(child: StudioElement(id:'native/library/readBook',child:FilledButton(style: FilledButton.styleFrom(padding: const EdgeInsets.symmetric(horizontal: 4), backgroundColor: const Color(0xff336f9b), minimumSize: const Size(0, 32)), onPressed: () => _read(book), child: const Text('قراءة', style: TextStyle(fontSize: 11)))))")
replace(p,"Expanded(child: OutlinedButton(style: OutlinedButton.styleFrom(padding: const EdgeInsets.symmetric(horizontal: 4), minimumSize: const Size(0, 32)), onPressed: valid ? () => _download(book) : null, child: const Text('حفظ', style: TextStyle(fontSize: 11))))","Expanded(child: StudioElement(id:'native/library/downloadBook',child:OutlinedButton(style: OutlinedButton.styleFrom(padding: const EdgeInsets.symmetric(horizontal: 4), minimumSize: const Size(0, 32)), onPressed: valid ? () => _download(book) : null, child: const Text('حفظ', style: TextStyle(fontSize: 11)))))")

# Bell: real lesson tile, not an independent demonstration.
p='modules/bell/lib/main.dart';imp(p)
replace(p,'  }) => LessonTile(\n    lesson: lesson,',"  }) => StudioElement(id:'native/notifications/lesson',child:LessonTile(\n    lesson: lesson,")
replace(p,"        ? () => _lessonActions(lesson, index, date: date)\n        : onTap,\n  );","        ? () => _lessonActions(lesson, index, date: date)\n        : onTap,\n  ));")
# Timetable: connect the real automatic solver entry in both original surfaces.
p='modules/jadwali/lib/features/timetable/timetable_page.dart';imp(p)
for old in [
    "FilledButton.icon(\n          onPressed: _isGenerating ? null : _generateAutomatically,\n          icon: const Icon(Icons.auto_awesome),\n          label: Text(_isGenerating ? 'جارٍ البحث…' : 'إصلاح الجدول ثم تحسينه'),\n        )",
    "FilledButton.icon(\n            onPressed: _isGenerating ? null : _generateAutomatically,\n            icon: const Icon(Icons.auto_awesome_outlined, size: 16),\n            label: Text(_isGenerating ? 'جارٍ التوزيع…' : 'توزيع الحصص'),\n          )",
]:
    replace(p,old,"StudioElement(id:'native/schedule/distribute',child:"+old+")")
# Khattati: the existing catalog reader is not the full independent planner.
p='lib/khattati_catalog.dart';imp(p)
replace(p,"return ListTile(title:Text('${r['title']}'),","return StudioElement(id:'native/khattati/lesson',child:ListTile(title:Text('${r['title']}'),")
replace(p,"onTap:()=>open(r));});}))]);","onTap:()=>open(r)));});}))]);")
# Offline import: local selection persists separately from published settings.
p='lib/main.dart'
replace(p,"import 'custom_page.dart';","import 'custom_page.dart';\nimport 'backup_cipher.dart';\nimport 'backup_password.dart';\nimport 'package:file_picker/file_picker.dart' show FilePicker,FileType;")
replace(p,"  bool _designLoading=false;","  bool _designLoading=false;\n  static const _localDesignKey='madrasati.admin.design.local.v1';\n  bool _localDesignBusy=false;")
replace(p,"    if(_designLoading||AdminDesign.repo.isEmpty","    if(_prefs.containsKey(_localDesignKey)||_localDesignBusy||_designLoading||AdminDesign.repo.isEmpty")
replace(p,"if(mounted)setState(()=>_remoteDesign=design);","if(mounted&&!_prefs.containsKey(_localDesignKey)&&!_localDesignBusy)setState(()=>_remoteDesign=design);")
replace(p,"try{final raw=_prefs.getString('madrasati.admin.design.v1');if(raw!=null)_remoteDesign=AdminDesign.parse(raw);}catch(_){}","try{final raw=_prefs.getString(_localDesignKey)??_prefs.getString('madrasati.admin.design.v1');if(raw!=null)_remoteDesign=AdminDesign.parse(raw);}catch(_){}")
replace(p,"  Future<void> _removeOldOwner() async {",'''  Future<void> _importLocalDesign() async {
    if(_localDesignBusy||_designLoading||_appLocked||_presentation)return;
    setState(()=>_localDesignBusy=true);
    try {
      final file=await FilePicker.pickFile(type:FileType.custom,allowedExtensions:['json','mdsb']);
      if(file==null)return;
      final length=await file.length();
      if(length==null||length>262144+BackupCipher.overhead)throw const FormatException('حجم إعدادات التصميم كبير');
      final bytes=await file.readAsBytes();
      if(bytes.length>262144+BackupCipher.overhead)throw const FormatException('حجم إعدادات التصميم كبير');
      String raw;
      if(BackupCipher.isEncrypted(bytes)){
        if(!mounted||_appLocked)return;
        final password=await backupPassword(_dialogContext,creating:false);
        if(password==null||!mounted)return;
        raw=utf8.decode(await BackupCipher.decrypt(bytes,password));
      }else{
        if(file.name.toLowerCase().endsWith('.mdsb'))throw const FormatException('ملف التصميم المشفر غير صالح');
        raw=utf8.decode(bytes);
      }
      final design=AdminDesign.parse(raw);
      if(!mounted||_appLocked)return;
      final ok=await showDialog<bool>(context:_dialogContext,builder:(c)=>AlertDialog(
        title:const Text('استيراد تصميم من إدارة مدرستي'),
        content:Text('سيُحفظ التصميم محلياً دون تغيير سجلات المدرسة. عناصر التصميم الفردية المقروءة: ${design.elementAppearance.length}. إعدادات الوظائف المتقدمة غير المدعومة لا تُنفّذ في هذا الإصدار التجريبي.'),
        actions:[TextButton(onPressed:()=>Navigator.pop(c,false),child:const Text('إلغاء')),FilledButton(onPressed:()=>Navigator.pop(c,true),child:const Text('تطبيق التصميم'))],
      ));
      if(ok!=true||!mounted||_appLocked)return;
      if(!await _prefs.setString(_localDesignKey,raw))throw StateError('تعذر حفظ التصميم');
      if(mounted)setState(()=>_remoteDesign=design);
    }catch(e){if(mounted)_message('تعذر استيراد التصميم: $e');}
    finally{if(mounted)setState(()=>_localDesignBusy=false);else _localDesignBusy=false;}
  }
  Future<void> _returnToPublishedDesign() async {
    if(_localDesignBusy||_appLocked||_presentation)return;
    setState(()=>_localDesignBusy=true);
    try{
      AdminDesign? published;
      final raw=_prefs.getString('madrasati.admin.design.v1');
      if(raw!=null){try{published=AdminDesign.parse(raw);}catch(_){}}
      if(!await _prefs.remove(_localDesignKey))throw StateError('تعذر إزالة اختيار التصميم المحلي');
      if(mounted)setState(()=>_remoteDesign=published);
      _lastDesignCheck=null;
    }catch(e){if(mounted)_message('$e');}
    finally{if(mounted)setState(()=>_localDesignBusy=false);else _localDesignBusy=false;}
    if(mounted)await _refreshDesign();
  }
  Future<void> _removeOldOwner() async {''')
replace(p,"        _card('المظهر وألوان التطبيق', [",'''        _card('التوافق مع إدارة مدرستي', [
          ListTile(leading:const Icon(Icons.settings_suggest_outlined),title:Text(_prefs.containsKey(_localDesignKey)?'تصميم محلي':'تصميم منشور'),
            subtitle:Text('خصائص عناصر مسجلة: ${_remoteDesign?.elementAppearance.length??0} · التحكم المرئي تجريبي؛ المحركات المتقدمة غير مكتملة')),
          ListTile(leading:const Icon(Icons.file_open_outlined),title:const Text('استيراد تصميم JSON أو MDSB محلياً'),enabled:!_localDesignBusy,onTap:_localDesignBusy?null:_importLocalDesign),
          if(_prefs.containsKey(_localDesignKey))ListTile(leading:const Icon(Icons.restore),title:const Text('العودة إلى التصميم المنشور'),enabled:!_localDesignBusy,onTap:_localDesignBusy?null:_returnToPublishedDesign),
        ]),
        const SizedBox(height: 10),
        _card('المظهر وألوان التطبيق', [''')

# Original Manager profile engine is applied at the actual native MaterialApp
# theme boundaries so nested module themes do not overwrite the configuration.
p='lib/main.dart'
replace(p,"import 'admin_design.dart';","import 'admin_design.dart';\nimport 'package:madrasati_cards/manager_appearance.dart';")
replace(p,"theme: _theme(Brightness.light),","theme: ManagerAppearance.theme(_theme(Brightness.light),_remoteDesign?.appearance??const {},'home'),")
replace(p,"darkTheme: _theme(Brightness.dark),","darkTheme: ManagerAppearance.theme(_theme(Brightness.dark),_remoteDesign?.appearance??const {},'home'),")
replace(p,"Section.khattati => KhattatiCatalogPage(design:_remoteDesign?.section('khattati')??const {}),","Section.khattati => Theme(data:StudioScope.theme(context,Theme.of(context),'khattati'),child:KhattatiCatalogPage(design:_remoteDesign?.section('khattati')??const {})),")
replace(p,"builder: (_) => TeacherHubPage(","builder: (c) => Theme(data:StudioScope.theme(c,Theme.of(c),'schoolTools'),child:TeacherHubPage(")
replace(p,"onAnalytics: () => afterClose(() => _openTool(SchoolTool.statistics)),\n      ),","onAnalytics: () => afterClose(() => _openTool(SchoolTool.statistics)),\n      )),")
p='modules/jadwali/lib/app/app.dart';imp(p)
replace(p,"theme: buildAppTheme(\n        dark: widget.darkOverride ?? InterfaceSettings.instance.dark,\n        design: InterfaceSettings.instance.design,\n      ),","theme: StudioScope.theme(context,buildAppTheme(\n        dark: widget.darkOverride ?? InterfaceSettings.instance.dark,\n        design: InterfaceSettings.instance.design,\n      ),'schedule'),")
p='modules/sajli/lib/main.dart';replace(p,'      theme: theme,',"      theme: StudioScope.theme(context,theme,'records'),")
p='modules/library/lib/user/user_library_app.dart';replace(p,'      theme: theme,',"      theme: StudioScope.theme(context,theme,'library'),")
p='lib/asilati/main.dart'
replace(p,"theme:appTheme(false),darkTheme:appTheme(true),","theme:StudioScope.theme(c,appTheme(false),'questions'),darkTheme:StudioScope.theme(c,appTheme(true),'questions'),")
# These constructors are compact and may be multiline. Scan matching
# parentheses with strings and comments excluded; abort on drift.
def wrap_theme(path,anchor,context,scope):
    src=read(path)
    if src.count(anchor)!=1:raise SystemExit('Theme anchor mismatch: '+path+' '+anchor)
    start=src.index(anchor)+len(anchor)-1
    depth=0
    end=None
    token=re.compile(r"//[^\n]*|/\*[\s\S]*?\*/|'(?:\\.|[^'\\])*'|\"(?:\\.|[^\"\\])*\"|[()]")
    for match in token.finditer(src,start):
        if match.group()=='(':depth+=1
        elif match.group()==')':
            depth-=1
            if depth==0:end=match.end();break
    if end is None:raise SystemExit('Unbalanced theme constructor: '+path)
    at=src.index(anchor)
    arg=src[at:end];before,expression=arg.split(':',1)
    replace(path,arg,before+': StudioScope.theme('+context+','+expression.strip()+",'"+scope+"')")
p='modules/bell/lib/main.dart';wrap_theme(p,'theme: ThemeData(','context','notifications')
p='lib/qawaemi/main.dart';wrap_theme(p,'darkTheme:ThemeData(','context','lists');wrap_theme(p,'theme:ThemeData(','context','lists')
# Khattati detail route requires its own theme because it uses the root Navigator.
p='lib/khattati_catalog.dart'
replace(p,'builder:(_)=>_PlanDetails(row:row,design:widget.design)','builder:(c)=>Theme(data:StudioScope.theme(c,Theme.of(c),\'khattati\'),child:_PlanDetails(row:row,design:widget.design))')

# Bind additional original editor controls using the exact Manager IDs.
p='lib/asilati/editor_widgets.dart'
replace(p,"Widget editorButton(BuildContext c,String label,IconData icon,VoidCallback? tap,{bool compact=false}) => OutlinedButton(",
    "Widget editorButton(BuildContext c,String label,IconData icon,VoidCallback? tap,{bool compact=false}) => StudioElement(id:StudioRuntime.roleId('questions','editorButton',label),child:OutlinedButton(")
replace(p,"textAlign:TextAlign.center))]));","textAlign:TextAlign.center))])));")
p='lib/asilati/inline_editor.dart'
replace(p,"TextField(key:ValueKey('question-text-","StudioElement(id:'native/questions/inlineText',child:TextField(key:ValueKey('question-text-")
replace(p,"hintText:'اكتب نص ${widget.word} هنا...')),if(rich)","hintText:'اكتب نص ${widget.word} هنا...'))),if(rich)")
p='lib/qawaemi/choice_sheet.dart'
old="TextField(decoration:const InputDecoration(hintText:'بحث…',prefixIcon:Icon(Icons.search)),onChanged:(q)=>setState(()=>query=q))"
replace(p,old,"StudioElement(id:'native/lists/choiceSearch',child:"+old+")")

# Merge the real drawer-order and custom-record workflow from the second integration branch.
rep=replace
p='lib/admin_design.dart'
rep(p,"  Iterable<Map<String,dynamic>> get drawerCards sync* {\n    yield* cards.where((c)=>(c['drawer']??c['visible'])==true&&c['target']!='none');\n    for(final value in sections.values){if(value is Map){for(final card in (value['cards'] as List? ?? []).whereType<Map>()){if(card['drawer']==true&&card['target']!='none')yield Map<String,dynamic>.from(card);}}}\n  }","""  Iterable<Map<String,dynamic>> get drawerCards {
    final rows=<Map<String,dynamic>>[
      ...cards.where((c)=>(c['drawer']??c['visible'])==true&&c['target']!='none'),
      for(final value in sections.values.whereType<Map>())
        for(final card in (value['cards'] as List? ?? []).whereType<Map>())
          if(card['drawer']==true&&card['target']!='none')Map<String,dynamic>.from(card),
    ];
    final order={for(var i=0;i<rows.length;i++)rows[i]['id']:i};
    rows.sort((a,b){
      final result=((a['drawerOrder'] as int?)??10001).compareTo((b['drawerOrder'] as int?)??10001);
      return result!=0?result:order[a['id']]!.compareTo(order[b['id']]!);
    });
    return rows;
  }""")

p='lib/design_contract.dart'
rep(p,"      if(row['shape']!=null && !shapes.contains(row['shape']))","      final drawerOrder=row['drawerOrder'];\n      if(drawerOrder!=null&&(drawerOrder is! int||drawerOrder<0||drawerOrder>10000))throw const FormatException('ترتيب القائمة الجانبية غير صالح');\n      if(row['shape']!=null && !shapes.contains(row['shape']))")

p='lib/custom_page_contract.dart'
rep(p,"import 'dart:convert';","import 'dart:convert';\nimport 'manager_row_workflow.dart';")
rep(p,"'addLabel','saveLabel'].contains(k)","'addLabel','saveLabel','beforeSaveWorkflow'].contains(k)")
rep(p,"    if(!fs.any((f)=>f['visible']==true))throw const FormatException('أبقِ حقلاً واحداً ظاهراً على الأقل');","    if(!fs.any((f)=>f['visible']==true))throw const FormatException('أبقِ حقلاً واحداً ظاهراً على الأقل');\n    ManagerRowWorkflow.validate(page);")

p='lib/custom_page.dart'
rep(p,"import 'custom_page_contract.dart';","import 'custom_page_contract.dart';\nimport 'manager_row_workflow.dart';")
rep(p,"_RecordForm(definition:d,initial:Map<String,dynamic>.from(row?['values'] as Map? ?? {}))","_RecordForm(definition:d,event:row==null?'create':'update',initial:Map<String,dynamic>.from(row?['values'] as Map? ?? {}))")
rep(p,"const _RecordForm({required this.definition,required this.initial});final Map<String,dynamic> definition,initial;","const _RecordForm({required this.definition,required this.initial,required this.event});final Map<String,dynamic> definition,initial;final String event;")
rep(p," void finish(){try{CustomPageContract.validateValues(widget.definition,values);Navigator.pop(context,values);}catch(e){setState(()=>error='$e');}}",""" bool finishing=false;
 Future<void> finish()async{
   if(finishing)return;setState(()=>finishing=true);
   bool returned=false;
   try{
     final result=ManagerRowWorkflow.run(widget.definition,values,event:widget.event);
     CustomPageContract.validateValues(widget.definition,result.values);
     if(result.notices.isNotEmpty){
       final yes=await showDialog<bool>(context:context,builder:(c)=>AlertDialog(
         title:const Text('ملاحظات قواعد الحفظ'),content:Text(result.notices.join('\\n')),
         actions:[TextButton(onPressed:()=>Navigator.pop(c,false),child:const Text('إلغاء')),FilledButton(onPressed:()=>Navigator.pop(c,true),child:const Text('متابعة الحفظ'))]));
       if(yes!=true)return;
     }
     if(!mounted)return;
     returned=true;Navigator.pop(context,result.values);
   }catch(e){if(mounted)setState(()=>error=e.toString());}
   finally{if(mounted&&!returned)setState(()=>finishing=false);}
 }""")
rep(p,"FilledButton.icon(onPressed:finish,icon:const Icon(Icons.save_outlined)","FilledButton.icon(onPressed:finishing?null:finish,icon:const Icon(Icons.save_outlined)")


pending['lib/manager_row_workflow.dart']=(here/'manager_row_workflow.dart').read_text(encoding='utf-8')
pending['test/manager_row_workflow_test.dart']=(here/'manager_row_workflow_test.dart').read_text(encoding='utf-8')
pending['modules/card_settings/lib/manager_appearance.dart']=(here/'manager_appearance.dart').read_text(encoding='utf-8')

# Sajli uses material_ui 1.11, not Flutter's Material ThemeData.
# Generate the same appearance implementation against Sajli's own widget types.
# Share the inherited scope and ID validator; do not remove or disable customization.
p='modules/sajli/lib/main.dart'
replace(p,"import 'package:madrasati_cards/studio_runtime.dart';",
        "import 'package:madrasati_cards/studio_runtime.dart' show StudioScope,StudioRuntime;\nimport 'studio_material_appearance.dart';")
replace(p,"theme: StudioScope.theme(context,theme,'records'),",
        "theme: SajliManagerAppearance.theme(theme,StudioScope.profile(context),'records'),")
s=read(p)
if s.count('StudioElement(')!=3:raise SystemExit('Sajli native element anchor count changed')
pending[p]=s.replace('StudioElement(','SajliStudioElement(')
appearance_source=(here/'manager_appearance.dart').read_text(encoding='utf-8')
runtime_source=(here/'studio_runtime.dart').read_text(encoding='utf-8')
if appearance_source.count("import 'package:flutter/material.dart';")!=1 or runtime_source.count('class StudioElement extends StatelessWidget')!=1:
    raise SystemExit('Sajli material bridge source anchor changed')
appearance_source=appearance_source.replace("import 'package:flutter/material.dart';","import 'package:material_ui/material_ui.dart';\nimport 'package:madrasati_cards/studio_runtime.dart' show StudioScope,StudioRuntime;")
appearance_source=appearance_source.replace('ManagerAppearance','SajliManagerAppearance')
element_source='class StudioElement extends StatelessWidget'+runtime_source.split('class StudioElement extends StatelessWidget',1)[1]
element_source=element_source.replace('StudioElement','SajliStudioElement').replace('ManagerAppearance','SajliManagerAppearance')
pending['modules/sajli/lib/studio_material_appearance.dart']=appearance_source+'\n'+element_source
pending['modules/sajli/test/studio_material_appearance_test.dart']=(here/'sajli_material_appearance_test.dart').read_text(encoding='utf-8')

# Exact shared runtime and tests.
pending['modules/card_settings/lib/studio_runtime.dart']=(here/'studio_runtime.dart').read_text(encoding='utf-8')
pending['test/studio_receiver_test.dart']=(here/'studio_receiver_test.dart').read_text(encoding='utf-8')

# The approved expanded Asilati tool collection has ten distinct native cards.
# The archived regression expected the older seven-card collection.
# Retain the original navigation checks, and verify every actual stable card key.
p='test/asilati/navigation_test.dart'
s=read(p)
old='final homeModules=[modules[0],modules[1],modules[8],modules[4],modules[5],modules[6],modules[7]];'
new='final homeModules=[modules[0],modules[1],modules[8],modules[4],modules[5],modules[6],modules[7],modules[2],modules[3],modules[9]];'
replace(p,old,new)
# The original assertions already compare every key and preserve navigation tests.
# Native Material cards often set their own color, radius and elevation.
# An inherited theme or a decoration behind them cannot override those values.
# Reconstruct only the direct Material surface, keeping its original child,
# key and ink callbacks. Unconfigured elements retain their original widget.
p='modules/card_settings/lib/studio_runtime.dart'
s=pending[p]
old='    final content=Theme(data:styled,child:media==null?child:MediaQuery(data:media.copyWith(textScaler:font==null?media.textScaler:TextScaler.linear(media.textScaler.scale(14)/14*font/14)),child:child));'
new="""    Widget nativeChild=child;
    final elevation=(s['elevation'] as num?)?.toDouble();
    if(child is Material && (bg!=null||shape!=null||shadow!=null||elevation!=null)){
      final original=child as Material;
      nativeChild=Material(
        key:original.key,type:original.type,
        color:original.type==MaterialType.transparency?original.color:bg??original.color,
        elevation:elevation??original.elevation,shadowColor:shadow??original.shadowColor,
        surfaceTintColor:bg==null?original.surfaceTintColor:Colors.transparent,
        textStyle:original.textStyle,
        shape:shape??original.shape,
        borderRadius:shape!=null?null:original.borderRadius,
        borderOnForeground:original.borderOnForeground,
        clipBehavior:original.clipBehavior,animationDuration:original.animationDuration,
        child:original.child,
      );
    }
    final content=Theme(data:styled,child:media==null?nativeChild:MediaQuery(data:media.copyWith(textScaler:font==null?media.textScaler:TextScaler.linear(media.textScaler.scale(14)/14*font/14)),child:nativeChild));"""
if s.count(old)!=1:raise SystemExit('Native Material surface anchor changed')
pending[p]=s.replace(old,new,1)

p='test/studio_receiver_test.dart'
s=pending[p]
if not s.rstrip().endswith('}'):raise SystemExit('Studio test suite anchor changed')
s=s.rstrip()[:-1]+"""
  testWidgets('explicit native Material surface receives individual style and retains ink action',(tester)async{
    var count=0;
    const key=ValueKey('original-tool');
    await tester.pumpWidget(MaterialApp(home:StudioScope(
      styles:StudioRuntime.read({'native/questions/tool/formula':{'background':'#123456','radius':19,'elevation':3}}),
      child:Scaffold(body:StudioElement(id:'native/questions/tool/formula',
        child:Material(key:key,color:Colors.red,borderRadius:BorderRadius.circular(8),
          child:InkWell(onTap:()=>count++,child:const SizedBox(width:100,height:60,child:Text('Formula')))))))));
    final surface=tester.widget<Material>(find.byKey(key));
    expect(surface.color,const Color(0xff123456));
    expect(surface.elevation,3);
    expect((surface.shape as RoundedRectangleBorder).borderRadius,BorderRadius.circular(19));
    await tester.tap(find.text('Formula'));
    expect(count,1);
    expect(tester.takeException(),isNull);
  });
}
"""
pending[p]=s


# Apply individual styles on original text and icon widgets, in addition to
# card/field/button surfaces. Preserve text semantics and callbacks.
p='modules/card_settings/lib/studio_runtime.dart'
s=pending[p]
old="final s=<String,dynamic>{if(scope!=null)...ManagerAppearance.component(StudioScope.profile(context),scope!,'card'),...StudioScope.style(context,id)};"
new="""final owner=scope??(id.split('/').length>1?id.split('/')[1]:'home');
    final category=child is TextField||child is TextFormField?'input':child is DropdownButtonFormField||child is DropdownButton?'dropdown':child is ButtonStyleButton||child is IconButton?'button':child is Text?'typography':child is Material||child is Card?'card':null;
    final s=<String,dynamic>{if(category!=null)...ManagerAppearance.component(StudioScope.profile(context),owner,category),...StudioScope.style(context,id)};"""
if s.count(old)!=1:raise SystemExit('Studio profile scope anchor changed')
s=s.replace(old,new)
old="shape:shape==null?null:WidgetStatePropertyAll<OutlinedBorder>(shape),"
new="""shape:shape==null?null:WidgetStatePropertyAll<OutlinedBorder>(shape),
        minimumSize:s['height']==null?null:WidgetStatePropertyAll(Size(0,(s['height'] as num).toDouble())),
        elevation:s['elevation']==null?null:WidgetStatePropertyAll((s['elevation'] as num).toDouble()),
        textStyle:font==null?null:WidgetStatePropertyAll(TextStyle(fontSize:font,fontFamily:family)),
        padding:s['padding']==null?null:WidgetStatePropertyAll(EdgeInsets.all(padding)),
        iconSize:iconSize==null?null:WidgetStatePropertyAll(iconSize),"""
if s.count(old)!=1:raise SystemExit('Studio button style anchor changed')
s=s.replace(old,new)
# When the original widget specifies a Material color, a gradient behind it
# is not visible. Make the original surface transparent only for gradients.
s=s.replace("original.type==MaterialType.transparency?original.color:bg??original.color,","original.type==MaterialType.transparency?original.color:gradient!=null?Colors.transparent:bg??original.color,")
s=s.replace("bg!=null||shape!=null||shadow!=null||elevation!=null","bg!=null||gradient!=null||shape!=null||shadow!=null||elevation!=null")
s=s.replace("surfaceTintColor:bg==null?original.surfaceTintColor:Colors.transparent,","surfaceTintColor:bg==null&&gradient==null?original.surfaceTintColor:Colors.transparent,")
# Avoid double padding and forced height on fields/buttons; their theme
# takes care of dimensions, leaving normal keyboard and focus behavior.
s=s.replace("height:(s['height'] as num?)?.toDouble(),child:Stack","height:category=='button'||category=='input'||category=='dropdown'?null:(s['height'] as num?)?.toDouble(),child:Stack")
s=s.replace("Padding(padding:EdgeInsets.all(padding),child:content)","Padding(padding:EdgeInsets.all(category=='button'?0:padding),child:content)")
pending[p]=s


# Fix the typed fixture, not the legacy-route safety assertion. The source ZIP
# may use an inferred Map<String,Object> list. Copy its records to dynamic maps.
p='test/design_contract_test.dart'
s=read(p)
anchor="(d['cards'] as List).add(legacy('custom_1795995612284'));"
if s.count(anchor)!=1:raise SystemExit('Legacy Khattati regression fixture anchor changed')
pending[p]=s.replace(anchor,"d['cards']=<Map<String,dynamic>>[for(final row in d['cards'] as List) Map<String,dynamic>.from(row as Map),legacy('custom_1795995612284')];")

# One atomic, validated settings state shared by the local and published sources.
# The raw canonical design is retained, including recognized advanced settings.
pending['lib/unified_receiver_settings.dart']="""import 'dart:convert';
import 'dart:typed_data';
import 'admin_design.dart';
import 'design_contract.dart';
import 'backup_cipher.dart';

class UnifiedReceiverSettings {
  static const key='madrasati.admin.design.state.v2';
  static const oldLocal='madrasati.admin.design.local.v1';
  static const oldPublished='madrasati.admin.design.v1';
  static const limit=262144;
  final String? local,published,previous;
  final bool useLocal;
  const UnifiedReceiverSettings({this.local,this.published,this.previous,this.useLocal=false});
  String? get active=>useLocal?local:published;
  static String validate(String raw){
    if(utf8.encode(raw).length>limit)throw const FormatException('حجم الإعدادات كبير');
    final document=DesignContract.parse(raw);
    AdminDesign.parse(jsonEncode(document));
    return jsonEncode(document);
  }
  static String? safe(Object? raw){
    if(raw is! String)return null;
    try{return validate(raw);}catch(_){return null;}
  }
  factory UnifiedReceiverSettings.load(String? stored,{String? legacyLocal,String? legacyPublished}){
    if(stored!=null){
      try{
        final d=jsonDecode(stored);
        if(d is Map&&d['schema']==1&&d['useLocal'] is bool){
          final l=safe(d['local']);
          return UnifiedReceiverSettings(local:l,published:safe(d['published']),previous:safe(d['previous']),useLocal:l!=null&&d['useLocal']==true);
        }
      }catch(_){}
    }
    final l=safe(legacyLocal);
    return UnifiedReceiverSettings(local:l,published:safe(legacyPublished),useLocal:l!=null);
  }
  String encode()=>jsonEncode({'schema':1,'local':local,'published':published,'previous':previous,'useLocal':useLocal});
  UnifiedReceiverSettings importLocal(String raw)=>UnifiedReceiverSettings(local:validate(raw),published:published,previous:local??published,useLocal:true);
  UnifiedReceiverSettings receive(String raw)=>UnifiedReceiverSettings(local:local,published:validate(raw),previous:previous,useLocal:useLocal);
  UnifiedReceiverSettings select(bool localMode)=>UnifiedReceiverSettings(local:local,published:published,previous:previous,useLocal:localMode&&local!=null);
  UnifiedReceiverSettings undo()=>previous==null?this:UnifiedReceiverSettings(local:previous,published:published,previous:local,useLocal:true);
  static Future<String> decode(Uint8List bytes,{String? password,bool encryptedExtension=false})async{
    if(bytes.isEmpty||bytes.length>limit+BackupCipher.overhead)throw const FormatException('ملف كبير أو فارغ');
    final encrypted=BackupCipher.isEncrypted(bytes);
    if(encryptedExtension&&!encrypted)throw const FormatException('ملف MDSB غير صالح');
    if(encrypted&&password==null)throw const FormatException('كلمة المرور مطلوبة');
    return validate(utf8.decode(encrypted?await BackupCipher.decrypt(bytes,password!):bytes));
  }
  static Future<Uint8List> export(String raw,{String? password})async{
    final bytes=Uint8List.fromList(utf8.encode(validate(raw)));
    return password==null?bytes:BackupCipher.encrypt(bytes,password);
  }
}
"""
p='lib/main.dart'
s=read(p)
start=s.index("  AdminDesign? _remoteDesign;")
end=s.index("  Future<void> _removeOldOwner() async {",start)
block=s[start:end]
if "_localDesignKey" not in block or "_returnToPublishedDesign" not in block:raise SystemExit('Receiver settings block changed')
# Retain compatible file picker implementation and authentication guard, replacing
# only the persistence and source selection logic.
block=block.replace("static const _localDesignKey='madrasati.admin.design.local.v1';","UnifiedReceiverSettings _unifiedDesign=const UnifiedReceiverSettings();")
block=block.replace("_prefs.containsKey(_localDesignKey)","_unifiedDesign.useLocal")
block=block.replace("final design=AdminDesign.parse(raw);await _prefs.setString('madrasati.admin.design.v1',raw);if(mounted&&!_unifiedDesign.useLocal&&!_localDesignBusy)setState(()=>_remoteDesign=design);","if(!_unifiedDesign.useLocal&&!_localDesignBusy)await _commitUnifiedDesign(_unifiedDesign.receive(raw));")
block=block.replace("if(!await _prefs.setString(_localDesignKey,raw))throw StateError('تعذر حفظ التصميم');\n      if(mounted)setState(()=>_remoteDesign=design);","await _commitUnifiedDesign(_unifiedDesign.importLocal(raw));")
a=block.index("      AdminDesign? published;")
b=block.index("      _lastDesignCheck=null;",a)
block=block[:a]+"      await _commitUnifiedDesign(_unifiedDesign.select(false));\n"+block[b:]
if '_localDesignKey' in block or 'setString(\'madrasati.admin.design.v1\'' in block:raise SystemExit('Legacy design write was not replaced')
block+="""
  Future<void> _commitUnifiedDesign(UnifiedReceiverSettings next)async{
    final parsed=next.active==null?null:AdminDesign.parse(next.active!);
    if(!await _prefs.setString(UnifiedReceiverSettings.key,next.encode()))throw StateError('تعذر حفظ الإعدادات');
    if(mounted)setState((){_unifiedDesign=next;_remoteDesign=parsed;});
  }
  Future<void> _activateSavedDesign({bool undo=false})async{
    if(_localDesignBusy||_designLoading||_appLocked||_presentation)return;
    setState(()=>_localDesignBusy=true);
    try{await _commitUnifiedDesign(undo?_unifiedDesign.undo():_unifiedDesign.select(true));}
    catch(e){if(mounted)_message('تعذر استعادة التصميم: $e');}
    finally{if(mounted)setState(()=>_localDesignBusy=false);}
  }
  Future<void> _exportUnifiedDesign({required bool encrypted})async{
    if(_localDesignBusy||_designLoading||_appLocked||_presentation)return;
    setState(()=>_localDesignBusy=true);
    try{
      final raw=_unifiedDesign.active;
      if(raw==null){if(mounted)_message('استورد تصميماً أو طبّق تصميماً منشوراً أولاً');return;}
      String? password;
      if(encrypted){password=await backupPassword(_dialogContext,creating:true);if(password==null)return;}
      if(!mounted||_appLocked||_presentation)return;
      final bytes=await UnifiedReceiverSettings.export(raw,password:password);
      if(!mounted||_appLocked||_presentation)return;
      final path=await FilePicker.saveFile(fileName:'madrasati-design.${encrypted?'mdsb':'json'}',bytes:bytes);
      if(mounted&&path!=null)_message('تم تصدير إعدادات التصميم');
    }catch(e){if(mounted)_message('تعذر تصدير الإعدادات: $e');}
    finally{if(mounted)setState(()=>_localDesignBusy=false);}
  }
"""
s=s[:start]+block+s[end:]
old="try{final raw=_prefs.getString(_localDesignKey)??_prefs.getString('madrasati.admin.design.v1');if(raw!=null)_remoteDesign=AdminDesign.parse(raw);}catch(_){}"
new="_unifiedDesign=UnifiedReceiverSettings.load(_prefs.getString(UnifiedReceiverSettings.key),legacyLocal:_prefs.getString(UnifiedReceiverSettings.oldLocal),legacyPublished:_prefs.getString(UnifiedReceiverSettings.oldPublished));\n    _remoteDesign=_unifiedDesign.active==null?null:AdminDesign.parse(_unifiedDesign.active!);"
if s.count(old)!=1:raise SystemExit('Unified design startup anchor changed')
s=s.replace(old,new)
s=s.replace("_prefs.containsKey(_localDesignKey)","_unifiedDesign.useLocal")
old="           if(_unifiedDesign.useLocal)ListTile(leading:const Icon(Icons.restore),title:const Text('العودة إلى التصميم المنشور'),enabled:!_localDesignBusy,onTap:_localDesignBusy?null:_returnToPublishedDesign),"
new=old+"""
           if(!_unifiedDesign.useLocal&&_unifiedDesign.local!=null)ListTile(leading:const Icon(Icons.folder_open),title:const Text('استعادة التصميم المحلي المحفوظ'),enabled:!_localDesignBusy,onTap:()=>_activateSavedDesign()),
           if(_unifiedDesign.previous!=null)ListTile(leading:const Icon(Icons.undo),title:const Text('استعادة التصميم السابق'),enabled:!_localDesignBusy,onTap:()=>_activateSavedDesign(undo:true)),
           ListTile(leading:const Icon(Icons.upload_file),title:const Text('تصدير إعدادات JSON'),enabled:!_localDesignBusy,onTap:()=>_exportUnifiedDesign(encrypted:false)),
           ListTile(leading:const Icon(Icons.lock_outline),title:const Text('تصدير إعدادات MDSB مشفرة'),enabled:!_localDesignBusy,onTap:()=>_exportUnifiedDesign(encrypted:true)),
"""
if s.count(old.strip())!=1:raise SystemExit('Unified design settings UI anchor changed')
s=s.replace(old.strip(),new.lstrip(),1)
s=s.replace("import 'backup_cipher.dart';","import 'backup_cipher.dart';\nimport 'unified_receiver_settings.dart';")
pending[p]=s

# Ensure the canonical state itself is tested, including rollback and source isolation.
pending['test/unified_receiver_settings_test.dart']="""import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import '../lib/unified_receiver_settings.dart';
String design(String title)=>jsonEncode({'schema':1,'cards':[{'id':'schedule','target':'schedule','title':title,'description':'','color':'#123456','icon':'calendar','visible':true}],'options':{'hero':true,'day':true,'metrics':true,'shortcuts':true,'descriptions':true,'decoration':true,'compact':false,'radius':20}});
void main(){
  test('local source persists and published refresh does not replace it',(){
    final s=const UnifiedReceiverSettings().receive(design('published')).importLocal(design('local')).receive(design('updated'));
    expect(jsonDecode(s.active!)['cards'][0]['title'],'local');
    final restored=UnifiedReceiverSettings.load(s.encode());
    expect(restored.active,s.active);
    expect(jsonDecode(restored.select(false).active!)['cards'][0]['title'],'updated');
    expect(restored.select(false).select(true).active,s.active);
  });
  test('undo restores previous local design and preserves publication',(){
    final s=const UnifiedReceiverSettings().receive(design('published')).importLocal(design('one')).importLocal(design('two'));
    expect(jsonDecode(s.undo().active!)['cards'][0]['title'],'one');
    expect(s.undo().published,s.published);
  });
  test('legacy migration and invalid import retain a valid source',(){
    final s=UnifiedReceiverSettings.load(null,legacyLocal:design('legacy'),legacyPublished:design('published'));
    expect(s.useLocal,true);
    expect(()=>s.importLocal('invalid'),throwsFormatException);
    expect(jsonDecode(s.active!)['cards'][0]['title'],'legacy');
  });
  test('JSON and encrypted export round trip',()async{
    final raw=design('school');
    expect(await UnifiedReceiverSettings.decode(await UnifiedReceiverSettings.export(raw)),UnifiedReceiverSettings.validate(raw));
    final bytes=await UnifiedReceiverSettings.export(raw,password:'strong-password-2026');
    expect(await UnifiedReceiverSettings.decode(bytes,password:'strong-password-2026',encryptedExtension:true),UnifiedReceiverSettings.validate(raw));
  });
}
"""


# Additional actual native helper controls, preserving their original callback.
for path,prefix,identity in [
 ('lib/asilati/ui.dart','Widget heading(', "StudioRuntime.roleId('questions','heading',title)"),
 ('lib/qawaemi/main.dart','Widget btn(', "StudioRuntime.roleId('lists','button',text)"),
 ('lib/qawaemi/main.dart','Widget tile(', "StudioRuntime.roleId('lists','tile',label)"),
 ('lib/qawaemi/main.dart','Widget hubCard(', "'native/lists/hubCard/'+i.toString()"),
 ('modules/sajli/lib/main.dart','Widget toggled(', "StudioRuntime.roleId('records','toggle',key)"),
]:
    # All are one-line expression helpers in the pinned source; preserve a
    # material_ui-native wrapper for Sajli rather than Flutter ThemeData.
    rows=[l for l in read(path).splitlines() if l.lstrip().startswith(prefix)]
    if len(rows)!=1 or not rows[0].endswith(';') or '=>' not in rows[0]:
        continue
    old=rows[0];i=old.index('=>')+2
    wrapper='SajliStudioElement' if path.startswith('modules/sajli/') else 'StudioElement'
    replace(path,old,old[:i]+wrapper+'(id:'+identity+',child:'+old[i:-1]+');')

# Stable identities exposed to the real settings editor, without any school
# values or personal records. Fixed source IDs are discoverable before opening
# a screen; dynamic role IDs are registered when their native widget mounts.
p='modules/card_settings/lib/studio_runtime.dart'
s=pending[p]
ids=set()
for path,source in pending.items():
    if path.startswith(('lib/','modules/')) and path.endswith('.dart'):
        ids.update(re.findall(r"'(native/[A-Za-z0-9_:/-]+)'",source))
for name in ['exams','bank','templates','grades','plans','schedule','audio','formula','draw','table']:
    ids.add('native/questions/tool/'+name)
ids={i for i in ids if not i.endswith('/')}
declaration="  static final Set<String> _registered={"+','.join(repr(i) for i in sorted(ids))+"};\n  static List<String> get registeredIds=>_registered.toList()..sort();\n  static void register(String id){if(_id.hasMatch(id))_registered.add(id);}\n"
s=s.replace('class StudioRuntime {\n','class StudioRuntime {\n'+declaration,1)
s=s.replace('    final owner=scope??','    StudioRuntime.register(id);\n    final owner=scope??',1)

# Explicitly styled native Card, Container, Text and Icon override local
# style values which inherited ThemeData alone cannot override.
old="    final content=Theme(data:styled,child:media==null?nativeChild:MediaQuery"
new="""    if(child is Text && (child as Text).data!=null && (fg!=null||font!=null||family!=null)){
      final original=child as Text;
      nativeChild=Text(original.data!,key:original.key,
        style:(original.style??const TextStyle()).copyWith(color:fg,fontSize:font,fontFamily:family),
        strutStyle:original.strutStyle,textAlign:original.textAlign,textDirection:original.textDirection,
        locale:original.locale,softWrap:original.softWrap,overflow:original.overflow,
        textScaler:original.textScaler,maxLines:original.maxLines,semanticsLabel:original.semanticsLabel,
        textWidthBasis:original.textWidthBasis,textHeightBehavior:original.textHeightBehavior,
        selectionColor:original.selectionColor);
    }
    if(child is Icon && (fg!=null||iconSize!=null)){
      final original=child as Icon;
      nativeChild=Icon(original.icon,key:original.key,size:iconSize??original.size,color:fg??original.color,
        semanticLabel:original.semanticLabel,textDirection:original.textDirection,
        fill:original.fill,weight:original.weight,grade:original.grade,opticalSize:original.opticalSize,
        shadows:original.shadows,applyTextScaling:original.applyTextScaling);
    }
    if(child is Card && (bg!=null||gradient!=null||shape!=null||shadow!=null||elevation!=null)){
      final original=child as Card;
      nativeChild=Card(key:original.key,color:gradient==null?bg??original.color:Colors.transparent,
        shadowColor:shadow??original.shadowColor,surfaceTintColor:bg==null&&gradient==null?original.surfaceTintColor:Colors.transparent,
        elevation:elevation??original.elevation,shape:shape??original.shape,
        borderOnForeground:original.borderOnForeground,margin:original.margin,clipBehavior:original.clipBehavior,
        semanticContainer:original.semanticContainer,child:original.child);
    }
    if(child is Container && ((child as Container).decoration==null||(child as Container).decoration is BoxDecoration) &&
       (bg!=null||gradient!=null||radius!=null||border!=null||shadow!=null)){
      final original=child as Container;
      final old=original.decoration as BoxDecoration? ?? BoxDecoration(color:original.color);
      final box=old.copyWith(color:gradient==null?bg??old.color:Colors.transparent,
        borderRadius:radius!=null&&old.shape!=BoxShape.circle?r:old.borderRadius,
        gradient:gradient==null?old.gradient:LinearGradient(colors:[bg??base.colorScheme.surface,gradient],transform:GradientRotation(((s['angle'] as num?)?.toDouble()??0)*3.141592653589793/180)),
        border:border==null?old.border:Border.all(color:border,width:width),
        boxShadow:shadow==null?old.boxShadow:[BoxShadow(color:shadow,blurRadius:(s['blur'] as num?)?.toDouble()??4,offset:Offset(0,(s['offset'] as num?)?.toDouble()??2))]);
      nativeChild=Container(key:original.key,alignment:original.alignment,padding:original.padding,
        decoration:box,foregroundDecoration:original.foregroundDecoration,constraints:original.constraints,
        margin:original.margin,transform:original.transform,transformAlignment:original.transformAlignment,
        clipBehavior:original.clipBehavior,child:original.child);
    }
    final content=Theme(data:styled,child:media==null?nativeChild:MediaQuery"""
if s.count(old)!=1:raise SystemExit('Native surface adapter anchor changed')
s=s.replace(old,new,1)
pending[p]=s
p='modules/sajli/lib/studio_material_appearance.dart'
s=pending[p]
old="  @override Widget build(BuildContext context){"
if s.count(old)!=1:raise SystemExit('Sajli registered element anchor changed')
pending[p]=s.replace(old,old+"\n    StudioRuntime.register(id);")

# In-app edit and export of the canonical, versioned shared design. Values are
# validated by both contracts before the settings state is changed.
pending['lib/receiver_appearance_editor.dart']="""import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:madrasati_cards/manager_appearance.dart';
import 'package:madrasati_cards/studio_runtime.dart';
import 'unified_receiver_settings.dart';

class ReceiverAppearanceEditor extends StatefulWidget{
  const ReceiverAppearanceEditor({super.key,required this.raw});
  final String raw;
  @override State<ReceiverAppearanceEditor> createState()=>_ReceiverAppearanceEditorState();
}
class _ReceiverAppearanceEditorState extends State<ReceiverAppearanceEditor>{
  late final document=Map<String,dynamic>.from(jsonDecode(widget.raw) as Map);
  late final profile=ManagerAppearance.read(document['appearancePreview']);
  late final elements=StudioRuntime.read(document['elementAppearance']);
  String scope='home',component='card',search='';
  String? selected,error;
  bool individual=false;
  Map<String,dynamic> get values=>individual?Map<String,dynamic>.from(elements[selected] as Map? ?? {}):ManagerAppearance.component(profile,scope,component);
  void change(String key,Object? value){
    setState((){
      final next=values;
      if(value==null){next.remove(key);}else{next[key]=value;}
      if(individual){
        if(selected==null)return;
        if(next.isEmpty){elements.remove(selected);}else{elements[selected!]=next;}
      }else{ManagerAppearance.setComponent(profile,scope,component,next);}
      error=null;
    });
  }
  Future<void> enterColor(String key)async{
    final controller=TextEditingController(text:values[key]?.toString()??'#176B59');
    final result=await showDialog<String>(context:context,builder:(c)=>AlertDialog(
      title:Text(key),content:TextField(controller:controller,maxLength:7,textDirection:TextDirection.ltr,decoration:const InputDecoration(labelText:'#RRGGBB')),
      actions:[TextButton(onPressed:()=>Navigator.pop(c),child:const Text('إلغاء')),FilledButton(onPressed:(){if(ManagerAppearance.colorPattern.hasMatch(controller.text))Navigator.pop(c,controller.text.toUpperCase());},child:const Text('تطبيق'))]));
    controller.dispose();
    if(mounted&&result!=null)change(key,result);
  }
  void save(){
    try{
      ManagerAppearance.read(profile);StudioRuntime.read(elements);
      document['appearancePreview']=profile;
      // Preserve actions and other non-visual metadata in the imported file.
      final before=document['elementAppearance'] as Map? ?? {};
      final merged=<String,dynamic>{};
      for(final id in {...before.keys,...elements.keys}){
        final original=before[id];
        final next=<String,dynamic>{if(original is Map)for(final e in original.entries)if(!StudioRuntime.colors.contains(e.key)&&!StudioRuntime.bounds.containsKey(e.key)&&e.key!='family')e.key.toString():e.value,...Map<String,dynamic>.from(elements[id] as Map? ?? {})};
        if(next.isNotEmpty)merged[id.toString()]=next;
      }
      document['elementAppearance']=merged;
      Navigator.pop(context,UnifiedReceiverSettings.validate(jsonEncode(document)));
    }catch(e){setState(()=>error=e.toString());}
  }
  @override Widget build(BuildContext context){
    final ids={...StudioRuntime.registeredIds,...elements.keys}.where((id)=>id.startsWith('native/$scope/')&&id.toLowerCase().contains(search.toLowerCase())).take(200).toList()..sort();
    final fields=(individual?{...StudioRuntime.colors,...StudioRuntime.bounds.keys,'family'}:ManagerAppearance.fields[component]!).toList()..sort();
    final current=values;
    return Scaffold(appBar:AppBar(title:const Text('محرر المظهر المشترك'),actions:[TextButton(onPressed:save,child:const Text('حفظ'))]),
      body:ListView(padding:const EdgeInsets.all(16),children:[
        SwitchListTile(title:const Text('تخصيص عنصر فردي'),value:individual,onChanged:(v)=>setState((){individual=v;selected=null;})),
        DropdownButtonFormField<String>(key:ValueKey(scope),initialValue:scope,items:[for(final s in ManagerAppearance.scopes)DropdownMenuItem(value:s,child:Text(s))],onChanged:(v)=>setState((){scope=v!;selected=null;})),
        if(!individual)DropdownButtonFormField<String>(initialValue:component,items:[for(final e in ManagerAppearance.components.entries)DropdownMenuItem(value:e.key,child:Text(e.value))],onChanged:(v)=>setState(()=>component=v!)),
        if(individual)...[
          TextField(decoration:const InputDecoration(labelText:'بحث في المعرّفات الأصلية'),onChanged:(v)=>setState(()=>search=v)),
          for(final id in ids)ListTile(selected:selected==id,title:Text(id),onTap:()=>setState(()=>selected=id),trailing:IconButton(icon:const Icon(Icons.copy),onPressed:()=>Clipboard.setData(ClipboardData(text:id)))),
          if(selected!=null)Text('العنصر المحدد: $selected'),
        ],
        if(!individual||selected!=null)...[
          StudioScope(styles:individual?{selected!:current}:{},appearance:individual?{}:{scope:{component:current}},
            child:Theme(data:ManagerAppearance.theme(Theme.of(context),individual?{}:{scope:{component:current}},scope),
              child:StudioElement(id:individual?selected!:'native/home/preview',scope:scope,child:Card(child:Padding(padding:const EdgeInsets.all(12),child:Column(children:[const Text('معاينة'),const TextField(decoration:InputDecoration(labelText:'حقل')),FilledButton(onPressed:(){},child:const Text('زر'))])))))),
          for(final k in fields)
            if(ManagerAppearance.colors.contains(k))ListTile(title:Text(k),subtitle:Text(current[k]?.toString()??'افتراضي'),leading:CircleAvatar(backgroundColor:ManagerAppearance.color(current,k)),onTap:()=>enterColor(k),trailing:IconButton(onPressed:()=>change(k,null),icon:const Icon(Icons.restore)))
            else if((individual?StudioRuntime.bounds:ManagerAppearance.ranges).containsKey(k))Builder(builder:(_){
              final range=(individual?StudioRuntime.bounds:ManagerAppearance.ranges)[k]!;
              final min=!individual&&component=='drawer'&&k=='width'?240.0:range.first;
              final max=!individual&&component=='drawer'&&k=='width'?360.0:!individual&&component=='card'&&k=='height'?480.0:range.last;
              return Column(children:[ListTile(title:Text(k),subtitle:Text(current[k]?.toString()??'افتراضي'),trailing:IconButton(icon:const Icon(Icons.restore),onPressed:()=>change(k,null))),Slider(min:min,max:max,value:((current[k] as num?)?.toDouble()??min).clamp(min,max).toDouble(),onChanged:(v)=>change(k,v.round()))]);
            })
            else if(ManagerAppearance.flags.contains(k))SwitchListTile(title:Text(k),value:current[k]==true,onChanged:(v)=>change(k,v))
            else if(k=='family')DropdownButtonFormField<String>(key:ValueKey('$scope/$component/$selected/family'),initialValue:current[k] as String?,decoration:const InputDecoration(labelText:'الخط'),items:[for(final name in ManagerAppearance.families)DropdownMenuItem(value:name,child:Text(name))],onChanged:(v)=>change(k,v))
            else if(k=='headerTitle')TextFormField(key:ValueKey('$scope/$component/header'),initialValue:current[k] as String?,maxLength:80,onChanged:(v)=>change(k,v),decoration:const InputDecoration(labelText:'عنوان القائمة')),
          OutlinedButton(onPressed:(){for(final k in current.keys.toList())change(k,null);},child:const Text('إعادة العنصر إلى المظهر الأصلي')),
        ],
        if(error!=null)Text(error!,style:TextStyle(color:Theme.of(context).colorScheme.error)),
        FilledButton(onPressed:save,child:const Text('حفظ المظهر محلياً')),
      ]));
  }
}
"""
p='lib/main.dart'
s=read(p)
s=s.replace("import 'unified_receiver_settings.dart';","import 'unified_receiver_settings.dart';\nimport 'receiver_appearance_editor.dart';",1)
anchor="  Future<void> _exportUnifiedDesign({required bool encrypted})async{"
method="""  Future<void> _editUnifiedAppearance()async{
    if(_localDesignBusy||_designLoading||_appLocked||_presentation)return;
    final raw=_unifiedDesign.active;
    if(raw==null){_message('استورد تصميماً أو اختر التصميم المنشور أولاً');return;}
    setState(()=>_localDesignBusy=true);
    try{
      final edited=await Navigator.of(_dialogContext).push<String>(MaterialPageRoute(builder:(_)=>ReceiverAppearanceEditor(raw:raw)));
      if(edited==null||!mounted||_appLocked||_presentation)return;
      await _commitUnifiedDesign(_unifiedDesign.importLocal(edited));
    }catch(e){if(mounted)_message('تعذر حفظ المظهر: $e');}
    finally{if(mounted)setState(()=>_localDesignBusy=false);}
  }
"""
if s.count(anchor)!=1:raise SystemExit('Appearance editor action anchor changed')
s=s.replace(anchor,method+anchor,1)
anchor="ListTile(leading:const Icon(Icons.upload_file),title:const Text('تصدير إعدادات JSON')"
if s.count(anchor)!=1:raise SystemExit('Appearance editor entry anchor changed')
s=s.replace(anchor,"ListTile(leading:const Icon(Icons.palette_outlined),title:const Text('محرر المظهر ومعرفات العناصر'),enabled:!_localDesignBusy,onTap:_editUnifiedAppearance),\n           "+anchor,1)
pending[p]=s


# Final receiver integration: retain old Manager IDs, catalogue the real pinned
# production source, bind native widgets without replacing their concrete type.
# Unbound constant/typed sites remain explicitly labelled; no false coverage.
import json, collections, hashlib

def native_tokens(s):
    n=len(s);i=0;out=[]
    def quoted(i):
        q=s[i];q=q*3 if s.startswith(q*3,i) else q;i+=len(q)
        while i<n:
            if s.startswith(q,i):return i+len(q)
            if s[i]=='\\':i+=2;continue
            if s.startswith('${',i):
                i+=2;depth=1
                while i<n and depth:
                    if s[i] in "'\"":i=quoted(i);continue
                    if s[i]=='{':depth+=1
                    elif s[i]=='}':depth-=1
                    i+=1
                continue
            i+=1
        return n
    while i<n:
        if s[i].isspace():i+=1;continue
        if s.startswith('//',i):
            j=s.find('\n',i);i=n if j<0 else j;continue
        if s.startswith('/*',i):
            j=s.find('*/',i+2);i=n if j<0 else j+2;continue
        start=i
        if s[i] in "'\"":i=quoted(i)
        elif re.match(r'[A-Za-z_$]',s[i]):
            i+=1
            while i<n and re.match(r'[A-Za-z0-9_$]',s[i]):i+=1
        else:i+=1
        out.append((s[start:i],start,i))
    return out

def native_scope(p):
    for prefix,name in [('lib/asilati/','questions'),('lib/qawaemi/','lists'),('lib/khattati','khattati'),('modules/jadwali/','schedule'),('modules/sajli/','records'),('modules/bell/','notifications'),('modules/library/','library'),('lib/teacher_hub','schoolTools'),('lib/school_tools','schoolTools'),('modules/card_settings/','shared')]:
        if p.startswith(prefix):return name
    return 'home'

kinds=set('FilledButton TextButton OutlinedButton ElevatedButton IconButton FloatingActionButton TextField TextFormField DropdownButton DropdownButtonFormField Checkbox CheckboxListTile Switch SwitchListTile Radio RadioListTile Slider RangeSlider ChoiceChip FilterChip ActionChip InputChip Chip Card Material ListTile ExpansionTile InkWell InkResponse GestureDetector PopupMenuButton SearchBar SegmentedButton AlertDialog SimpleDialog SimpleDialogOption Drawer NavigationBar BottomNavigationBar NavigationRail TabBar AppBar SliverAppBar Scaffold Text Icon Image InputDecorator DataTable PaginatedDataTable Table LinearProgressIndicator CircularProgressIndicator Tooltip Divider VerticalDivider Badge Banner SnackBar BottomSheet InteractiveViewer ReorderableListView ListView GridView SingleChildScrollView ExpansionPanelList Form Container DecoratedBox DropdownMenuItem PopupMenuItem PopupMenuDivider NavigationDestination BottomNavigationBarItem NavigationRailDestination Tab DataColumn DataRow DataCell ExpansionPanel ExpansionPanelRadio TextSpan'.split())
typed=set('DropdownMenuItem PopupMenuItem PopupMenuDivider NavigationDestination BottomNavigationBarItem NavigationRailDestination Tab DataColumn DataRow DataCell ExpansionPanel ExpansionPanelRadio TextSpan AppBar SliverAppBar TabBar Scaffold SnackBar AlertDialog SimpleDialog SimpleDialogOption'.split())
slots=set('child title subtitle label leading trailing icon content body header footer prefixIcon suffixIcon placeholder empty avatar secondary'.split())
variants=set('icon builder separated count extent custom adaptive rich asset network file memory filled filledTonal tonalIcon filledTonalIcon outlined extended small large directional'.split())
paths=list((root/'lib').rglob('*.dart'))
for module in ('jadwali','sajli','bell','library','card_settings'):
    paths.extend((root/'modules'/module/'lib').rglob('*.dart'))
rows=[];imports={}
for f in sorted(paths):
    p=f.relative_to(root).as_posix();sc=native_scope(p)
    if p.startswith('modules/library/lib/admin/') or f.name in {'main_admin.dart','main_user.dart','admin_design.dart','design_contract.dart','custom_page_contract.dart','studio_runtime.dart','manager_appearance.dart','studio_material_appearance.dart','receiver_appearance_editor.dart','unified_receiver_settings.dart','native_source_registry.dart'}:continue
    src=read(p)
    if not re.search(r'(?:flutter/material|material_ui/material_ui)\.dart|(?m:^[ \t]*part of )',src):continue
    t=native_tokens(src);a=[x[0] for x in t];pairs={};stack=[]
    for j,v in enumerate(a):
        if v in ('(','[','{'):stack.append(j)
        elif v in (')',']','}') and stack and a[stack[-1]]=={')':'(',']':'[','}':'{'}[v]:pairs[stack.pop()]=j
    constants=[]
    for j,v in enumerate(a):
        if v!='const':continue
        k=j+1
        while k<len(a) and k<j+30 and a[k] not in ('(','[','{','=',';',')',','):k+=1
        if k>=len(a) or k>=j+30:continue
        if a[k] in ('(','[','{') and k in pairs:constants.append((j,pairs[k]))
        elif a[k]=='=':
            z=k+1
            while z<len(a) and a[z]!=';':z=pairs.get(z,z)+1
            constants.append((j,z))
    counts=collections.Counter();edits=[];visual=False
    for j,v in enumerate(a):
        if v not in kinds or j and a[j-1] in ('.','class','extends','implements','is','as','@','new','factory'):continue
        k=j+1
        if k+1<len(a) and a[k]=='.':
            if a[k+1] not in variants:continue
            k+=2
        if k<len(a) and a[k]=='<':
            dep=1;k+=1
            while k<len(a) and dep:
                if a[k]=='<':dep+=1
                elif a[k]=='>':dep-=1
                k+=1
        if k>=len(a) or a[k]!='(' or k not in pairs:continue
        end=pairs[k];start=t[j][1];stop=t[end][2];counts[v]+=1
        slug=re.sub('[^a-zA-Z0-9_-]','-',p.removesuffix('.dart').replace('modules/','').replace('/lib/','/').removeprefix('lib/'))
        if len(slug)>43:slug=slug[:31]+'-'+hashlib.sha256(p.encode()).hexdigest()[:10]
        ident=f'native/{sc}/{slug}/{v}-{counts[v]:03d}'
        assert len(ident)<=92,ident
        direct_const=j>0 and a[j-1]=='const';prior=j-1 if direct_const else j
        outer_const=any(b<=j<=e and b!=j-1 for b,e in constants)
        named=prior>=2 and a[prior-1]==':' and a[prior-2] in slots
        before=src[max(0,start-300):start]
        existing=bool(re.search(r'(?:Sajli)?StudioElement\(id:[^\n]{0,240},child:\s*(?:const\s*)?
    dest=root/path
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(data,encoding='utf-8')
print('Applied verified receiver integration to',len(pending),'files')
,before))
        mode='source-only'
        if named and v not in typed and not existing and (not outer_const or direct_const):
            wrapper='SajliStudioElement' if sc=='records' else 'StudioElement'
            pos=t[prior][1] if direct_const else start
            prefix=('const ' if direct_const else '')+wrapper+'(id:'+repr(ident)+',child:'
            edits.extend([(pos,1,prefix),(stop,0,')')]);mode='visual';visual=True
        elif not outer_const and not direct_const:
            edits.extend([(start,1,'StudioRuntime.bind('+repr(ident)+','),(stop,0,')')]);mode='identity'
        if mode=='source-only' and existing:mode='existing'
        args=src[t[k][2]:stop-1];label=''
        m=re.search(r"(?:labelText\s*:\s*|(?:title|label|child)\s*:\s*(?:const\s+)?Text\(\s*|^\s*)['\"]([^'\"\n$]{1,70})['\"]",args)
        if m:label=m.group(1)
        rows.append(dict(id=ident,scope=sc,kind=v,file=p,label=label,binding=mode))
    if edits:
        for pos,order,value in sorted(edits,key=lambda x:(x[0],x[1]),reverse=True):src=src[:pos]+value+src[pos:]
        pending[p]=src
        part=re.search(r"(?m)^\s*part of ['\"]([^'\"]+)['\"]\s*;",src)
        owner=(f.parent/part.group(1)).resolve().relative_to(root).as_posix() if part else p
        imports[owner]=(sc,visual or imports.get(owner,('',False))[1])
for p,(sc,visual) in imports.items():
    src=read(p);needed=[]
    if 'package:madrasati_cards/studio_runtime.dart' not in src:needed.append("import 'package:madrasati_cards/studio_runtime.dart'"+(" show StudioRuntime" if sc=='records' else '')+";")
    elif sc!='records' and visual and re.search(r"import 'package:madrasati_cards/studio_runtime.dart' show [^;]+;",src):
        src=re.sub(r"import 'package:madrasati_cards/studio_runtime.dart' show [^;]+;","import 'package:madrasati_cards/studio_runtime.dart';",src,count=1)
    if sc=='records' and visual and 'studio_material_appearance.dart' not in src:needed.append("import 'package:sajli/studio_material_appearance.dart' show SajliStudioElement;")
    if needed:
        m=re.search(r'(?m)^import\s+',src)
        if not m:raise SystemExit('Native registry import owner has no imports: '+p)
        src=src[:m.start()]+'\n'.join(needed)+'\n'+src[m.start():]
    pending[p]=src
assert len({r['id'] for r in rows})==len(rows)
def dq(v):return json.dumps(v,ensure_ascii=False).replace('
    dest=root/path
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(data,encoding='utf-8')
print('Applied verified receiver integration to',len(pending),'files')
,'\\
    dest=root/path
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(data,encoding='utf-8')
print('Applied verified receiver integration to',len(pending),'files')
)
dart=['// Generated from the pinned source; contains no school records.', 'const nativeSourceRegistry=<String,Map<String,String>>{']
for row in rows:dart.append(dq(row['id'])+':{'+','.join(dq(k)+':'+dq(v) for k,v in row.items() if k!='id')+'},')
dart.append('};')
pending['modules/card_settings/lib/native_source_registry.dart']='\n'.join(dart)+'\n'
pending['assets/native_source_registry.json']=json.dumps({'schema':1,'elements':rows},ensure_ascii=False,indent=2)+'\n'
print('Native source registry:',len(rows),'sites;',dict(collections.Counter(r['binding'] for r in rows)))

# Actual native runtime identities preserve widget/item types and callbacks.
p='modules/card_settings/lib/studio_runtime.dart'
src=pending[p]
src=src.replace("import 'manager_appearance.dart';","import 'manager_appearance.dart';\nimport 'native_source_registry.dart';",1)
src=src.replace("static List<String> get registeredIds=>_registered.toList()..sort();","""static List<String> get registeredIds=>{..._registered,...nativeSourceRegistry.keys}.toList()..sort();
  static Map<String,String> metadata(String id)=>nativeSourceRegistry[id]??const {};
  static bool visualId(String id)=>nativeSourceRegistry[id]?['binding']=='visual'||(!nativeSourceRegistry.containsKey(id)&&_registered.contains(id));
  static final _identities=Expando<Set<String>>('native source identity');
  static T bind<T extends Object>(String id,T value){
    register(id);
    if(_id.hasMatch(id)){(_identities[value]??=<String>{}).add(id);}
    return value;
  }
  static Set<String> identities(Object value)=>Set.unmodifiable(_identities[value]??const <String>{});""",1)
# Expand per-element entry capacity while retaining the canonical document
# byte limit. Do not permit unbounded runtime data.
src=src.replace("raw.length>600","raw.length>6000",1)
# Catalog-only text/containers need no heavyweight theme/stack when a style
# was not requested. Established Manager roles retain their stable tree.
anchor="    // Keep a stable widget tree when a configuration changes"
src=src.replace(anchor,"    if(s.isEmpty&&nativeSourceRegistry.containsKey(id))return child;\n"+anchor,1)
pending[p]=src
p='modules/sajli/lib/studio_material_appearance.dart'
src=pending[p]
anchor="    // Keep a stable widget tree when a configuration changes"
src=src.replace(anchor,"    if(s.isEmpty&&StudioRuntime.metadata(id).isNotEmpty)return child;\n"+anchor,1)
pending[p]=src

# Let the editor search the entire source catalog, distinguish visual from
# identity-only sites, and export the exact same list for Manager.
p='lib/receiver_appearance_editor.dart'
src=pending[p]
src=src.replace("String scope='home',component='card',search='';","String scope='home',component='card',search='';\n  int page=0;\n  static const pageSize=80;",1)
old="    final ids={...StudioRuntime.registeredIds,...elements.keys}.where((id)=>id.startsWith('native/$scope/')&&id.toLowerCase().contains(search.toLowerCase())).take(200).toList()..sort();"
new="""    final ids={...StudioRuntime.registeredIds,...elements.keys}.where((id){
      final meta=StudioRuntime.metadata(id);
      return id.startsWith('native/$scope/')&&('$id ${meta['kind']??''} ${meta['label']??''} ${meta['file']??''}').toLowerCase().contains(search.toLowerCase());
    }).toList()..sort();
    final pages=ids.isEmpty?1:(ids.length/pageSize).ceil();
    final currentPage=page.clamp(0,pages-1).toInt();"""
if src.count(old)!=1:raise SystemExit('Registry editor search anchor changed')
src=src.replace(old,new)
src=src.replace("scope=v!;selected=null;","scope=v!;selected=null;page=0;",1)
src=src.replace("individual=v;selected=null;","individual=v;selected=null;page=0;if(!v&&scope=='shared')scope='home';",1)
src=src.replace("for(final s in ManagerAppearance.scopes)","for(final s in {...ManagerAppearance.scopes,if(individual)'shared'})",1)
src=src.replace("onChanged:(v)=>setState(()=>search=v)","onChanged:(v)=>setState((){search=v;page=0;selected=null;})",1)
old="          for(final id in ids)ListTile(selected:selected==id,title:Text(id),onTap:()=>setState(()=>selected=id),trailing:IconButton(icon:const Icon(Icons.copy),onPressed:()=>Clipboard.setData(ClipboardData(text:id)))),"
new="""          Text('عدد المواضع: ${ids.length} · الصفحة ${currentPage+1} من $pages'),
          Row(children:[IconButton(onPressed:currentPage==0?null:()=>setState(()=>page=currentPage-1),icon:const Icon(Icons.chevron_right)),IconButton(onPressed:currentPage+1>=pages?null:()=>setState(()=>page=currentPage+1),icon:const Icon(Icons.chevron_left))]),
          for(final id in ids.skip(currentPage*pageSize).take(pageSize))ListTile(
            selected:selected==id,title:Text(StudioRuntime.metadata(id)['label']?.isNotEmpty==true?StudioRuntime.metadata(id)['label']!:id),
            subtitle:Text('$id\\n${StudioRuntime.visualId(id)?'تحكم مرئي':'معرّف / فهرسة فقط'}'),
            onTap:StudioRuntime.visualId(id)?()=>setState(()=>selected=id):null,
            trailing:IconButton(icon:const Icon(Icons.copy),onPressed:()=>Clipboard.setData(ClipboardData(text:id)))),
          OutlinedButton.icon(onPressed:()async{
            final bytes=Uint8List.fromList(utf8.encode(jsonEncode({'schema':1,'elements':[for(final id in StudioRuntime.registeredIds){'id':id,...StudioRuntime.metadata(id),'visual':StudioRuntime.visualId(id)}]})));
            await FilePicker.saveFile(fileName:'madrasati-native-source-registry.json',bytes:bytes);
          },icon:const Icon(Icons.download),label:const Text('تصدير فهرس العناصر الكامل')),"""
if src.count(old)!=1:raise SystemExit('Registry list anchor changed')
src=src.replace(old,new)
src=src.replace("import 'dart:convert';","import 'dart:convert';\nimport 'dart:typed_data';\nimport 'package:file_picker/file_picker.dart' show FilePicker;",1)
pending[p]=src

# Preserve and validate Manager's non-executable original-card appearance
# and icon favourites, rather than accepting unvalidated metadata.
p='lib/unified_receiver_settings.dart'
src=pending[p]
src=src.replace("    AdminDesign.parse(jsonEncode(document));","""    final origins=document['appearanceOrigins'];
    if(origins!=null){
      if(origins is! Map||origins.length>600)throw const FormatException('تصاميم أصلية غير صالحة');
      for(final e in origins.entries){
        final v=e.value;
        if(e.key is! String||(e.key as String).length>100||v is! Map||v.keys.any((k)=>!{'color','icon','shape'}.contains(k))||!DesignContract.colorPattern.hasMatch('${v['color']}')||!DesignContract.iconKeys.contains(v['icon'])||(v.containsKey('shape')&&!DesignContract.shapes.contains(v['shape'])))throw const FormatException('تصميم أصلي غير صالح');
      }
    }
    final favorites=document['iconFavorites'];
    if(favorites!=null&&(favorites is! List||favorites.length>DesignContract.iconKeys.length||favorites.any((v)=>!DesignContract.iconKeys.contains(v))||favorites.toSet().length!=favorites.length))throw const FormatException('مفضلة الأيقونات غير صالحة');
    document.remove('replacementHistory');
    AdminDesign.parse(jsonEncode(document));""",1)
pending[p]=src

# New tests validate the actual pinned source catalog and type-preserving
# identity path, not a fixed synthetic count from another version.
pending['test/native_source_registry_test.dart']="""import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:madrasati_cards/studio_runtime.dart';
void main(){
  test('registry covers the actual home and eight native sections',(){
    final ids=StudioRuntime.registeredIds;
    expect(ids.length,greaterThan(3000));
    expect(ids.toSet().length,ids.length);
    for(final scope in ['home','schedule','records','notifications','library','lists','questions','khattati','schoolTools']){
      expect(ids.any((id)=>id.startsWith('native/$scope/')),isTrue);
      expect(ids.any((id)=>id.startsWith('native/$scope/')&&StudioRuntime.visualId(id)),isTrue);
    }
  });
  test('typed controls preserve exact object, key and callback',(){
    var calls=0;
    final original=TextButton(key:const ValueKey('real'),onPressed:()=>calls++,child:const Text('real'));
    final TextButton bound=StudioRuntime.bind('native/home/test/typed',original);
    expect(identical(bound,original),isTrue);
    expect(StudioRuntime.identities(bound),contains('native/home/test/typed'));
    bound.onPressed!();expect(calls,1);
    final cell=DataCell(const Text('value'));
    final DataCell tagged=StudioRuntime.bind('native/home/test/cell',cell);
    expect(identical(cell,tagged),isTrue);
  });
}
"""

for path,data in pending.items():
    dest=root/path
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(data,encoding='utf-8')
print('Applied verified receiver integration to',len(pending),'files')
