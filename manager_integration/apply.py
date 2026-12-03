"""Apply the runtime integration to the unchanged 1.4.6 ZIP.
Fail on missing anchors; prepare all changes before replacing source files.
"""
from pathlib import Path
import sys
root=Path(sys.argv[1]).resolve()
here=Path(__file__).resolve().parent
pending={}
def read(name):
    return pending.get(name,(root/name).read_text(encoding='utf-8'))
def rep(name,old,new):
    s=read(name)
    if s.count(old)!=1:
        raise SystemExit('Integration anchor mismatch: '+name+' / '+old[:100])
    pending[name]=s.replace(old,new,1)

p='lib/admin_design.dart'
rep(p,"import 'design_contract.dart';","import 'design_contract.dart';\nimport 'manager_appearance.dart';")
rep(p,"[this.sections=const {},this.customPages=const {}]","[this.sections=const {},this.customPages=const {},this.appearance=const {}]")
rep(p,"final Map<String,dynamic> sections,customPages;","final Map<String,dynamic> sections,customPages,appearance;")
rep(p,"Map<String,dynamic>.from(d['customPages'] as Map? ?? {}));","Map<String,dynamic>.from(d['customPages'] as Map? ?? {}),ManagerAppearance.read(d['appearancePreview']));")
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

p='lib/main.dart'
rep(p,"import 'admin_design.dart';","import 'admin_design.dart';\nimport 'manager_appearance.dart';\nimport 'manager_local_design.dart';")
rep(p,"  bool _designLoading=false;","  bool _designLoading=false, _localDesignActive=false;\n  bool _localDesignBusy=false;")
rep(p,"if(_designLoading||AdminDesign.repo.isEmpty","if(_localDesignActive||_designLoading||AdminDesign.repo.isEmpty")
rep(p,"final design=AdminDesign.parse(raw);await _prefs.setString('madrasati.admin.design.v1',raw);if(mounted)setState(()=>_remoteDesign=design);","final design=AdminDesign.parse(raw);if(_localDesignActive)return;await _prefs.setString('madrasati.admin.design.v1',raw);if(mounted&&!_localDesignActive)setState(()=>_remoteDesign=design);")
rep(p,"    unawaited(_refreshDesign());\n    if(_prefs.getBool('madrasati.owner.removed.v1')","    try{final local=_prefs.getString(ManagerLocalDesign.key);if(local!=null){_remoteDesign=ManagerLocalDesign.parse(local);_localDesignActive=true;}}catch(_){}\n    unawaited(_refreshDesign());\n    if(_prefs.getBool('madrasati.owner.removed.v1')")
rep(p,"  Future<void> _removeOldOwner() async {","""  Future<void> _importManagerDesign() async {
    if(_appLocked||_presentation||_localDesignBusy)return;
    _localDesignBusy=true;
    try{
      final raw=await ManagerLocalDesign.pick();
      if(raw==null||!mounted||_appLocked||_presentation)return;
      final candidate=ManagerLocalDesign.parse(raw);
      final yes=await showDialog<bool>(context:_dialogContext,builder:(c)=>AlertDialog(
        title:const Text('استيراد تصميم من إدارة مدرستي'),
        content:Text('عدد البطاقات: '+candidate.cards.length.toString()+'\\nسيُحفظ التصميم محلياً وتبقى سجلات المدرسة كما هي. يتوقف التحديث التلقائي للتصميم حتى استعادة التصميم المنشور.'),
        actions:[TextButton(onPressed:()=>Navigator.pop(c,false),child:const Text('إلغاء')),FilledButton(onPressed:()=>Navigator.pop(c,true),child:const Text('تطبيق'))]));
      if(yes!=true||!mounted||_appLocked||_presentation)return;
      if(!await _prefs.setString(ManagerLocalDesign.key,raw))throw StateError('تعذر حفظ التصميم المحلي');
      if(mounted){setState((){_localDesignActive=true;_remoteDesign=candidate;});_message('تم تطبيق إعدادات التصميم المدعومة محلياً');}
    }catch(e){if(mounted)_message('لم يُطبّق التصميم: '+e.toString());}finally{_localDesignBusy=false;}
  }
  Future<void> _restoreManagerDesign() async {
    if(_appLocked||_presentation||_localDesignBusy||!_localDesignActive)return;
    _localDesignBusy=true;
    try{
      AdminDesign? previous;
      final raw=_prefs.getString('madrasati.admin.design.v1');
      if(raw!=null){try{previous=AdminDesign.parse(raw);}catch(_){}}
      if(!await _prefs.remove(ManagerLocalDesign.key))throw StateError('تعذرت الاستعادة');
      if(mounted){setState((){_localDesignActive=false;_remoteDesign=previous;_lastDesignCheck=null;});_message('تمت استعادة التصميم السابق دون حذف السجلات');unawaited(_refreshDesign());}
    }catch(e){if(mounted)_message(e.toString());}finally{_localDesignBusy=false;}
  }
  Future<void> _removeOldOwner() async {""")
rep(p,"    theme: _theme(Brightness.light),\n    darkTheme: _theme(Brightness.dark),","    theme: ManagerAppearance.apply(_theme(Brightness.light),_remoteDesign?.appearance??{},'home'),\n    darkTheme: ManagerAppearance.apply(_theme(Brightness.dark),_remoteDesign?.appearance??{},'home'),")
rep(p,"    final cfg=_remoteDesign?.section(section.name)??{};\n    final extras=_extraCards(context,section.name);","""    return Theme(data:ManagerAppearance.apply(Theme.of(context),_remoteDesign?.appearance??{},section.name),
      child:Builder(builder:(context)=>_sectionContent(context,section,child)));
  }
  Widget _sectionContent(BuildContext context,Section section,Widget child){
    final cfg=_remoteDesign?.section(section.name)??{};
    final extras=_extraCards(context,section.name);""")
rep(p,"        const Divider(height: 24),\n        ListTile(\n          leading: const Icon(Icons.settings_outlined),","""        const Divider(height: 24),
        if(!_presentation&&!_appLocked)ListTile(
          key:const ValueKey('manager-local-import'),leading:const Icon(Icons.file_open_outlined),
          title:const Text('استيراد إعدادات الإدارة محلياً'),
          subtitle:Text(_localDesignActive?'تصميم محلي نشط':'استيراد JSON متوافق'),
          onTap:(){Navigator.of(context).pop();_importManagerDesign();}),
        if(_localDesignActive&&!_presentation&&!_appLocked)ListTile(
          key:const ValueKey('manager-local-restore'),leading:const Icon(Icons.restore),
          title:const Text('استعادة التصميم المنشور'),
          onTap:(){Navigator.of(context).pop();_restoreManagerDesign();}),
        ListTile(
          leading: const Icon(Icons.settings_outlined),""")
for name in ('manager_appearance.dart','manager_local_design.dart'):
    pending['lib/'+name]=(here/name).read_text(encoding='utf-8')
pending['test/manager_integration_test.dart']=(here/'manager_integration_test.dart').read_text(encoding='utf-8')
for name,value in pending.items():
    (root/name).write_text(value,encoding='utf-8')
print('Studio integration applied:',', '.join(pending))
