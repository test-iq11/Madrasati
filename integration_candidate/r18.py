from pathlib import Path
import sys,re,json,shutil
root=Path(sys.argv[1]); removed_ids=set()
def read(p):return (root/p).read_text(encoding='utf-8')
def write(p,s):(root/p).write_text(s,encoding='utf-8')
def rep(p,a,b,n=1):
 s=read(p);assert s.count(a)==n,(p,a,s.count(a));write(p,s.replace(a,b))
def drop_lines(p,pred):
 s=read(p);write(p,''.join(l for l in s.splitlines(True) if not pred(l)))
# Fix actual build 188 diagnostics without weakening tests.
p='lib/unified_design_settings.dart'
rep(p,'return parse(jsonEncode(d));','return UnifiedDesignSettings.parse(jsonEncode(d));',3)
rep(p,'return parse(utf8.decode(clear));','return UnifiedDesignSettings.parse(utf8.decode(clear));')
rep('test/unified_design_settings_test.dart',"import '../lib/unified_design_settings.dart';","import 'package:madrasati/unified_design_settings.dart';")
rep('test/unified_design_settings_test.dart',"import '../lib/backup_cipher.dart';","import 'package:madrasati/backup_cipher.dart';")
rep('test/shared_module_settings_test.dart',"'week':[for(final day in s.week)[for(final l in day.take(6)){","'week':[for(final day in s.week)[for(final l in day.take(6))<String,dynamic>{")
# Remove home book preview only. Retain real grade, subject, book navigation.
p='modules/library/lib/user/user_library_app.dart';s=read(p);start=s.index("          if(shown('books'))...[");end=s.index("          NativeElement.visual('native/library/library-user-user_library_app/OutlinedButton-001'",start)
removed_ids.update(re.findall(r"'((?:native/)[^']+)'",s[start:end]));write(p,s[:start]+s[end:]);rep(p,"'اختر الصف لتصفية الكتب'","'اختر الصف للوصول إلى مواده'")
rep(p,"selected: (_gradeId ?? _visibleGrades().firstOrNull?['id']?.toString()) == grade['id'].toString(), onSelected: (_) => setState(() => _gradeId = grade['id'].toString())","selected: false, onSelected: (_) => _go('subjects', stageId: grade['stageId'].toString(), gradeId: grade['id'].toString())")
# Remove embedded Khattati source, assets, native bridge and all entry points.
for p in ['lib/khattati','assets/khattati']:
 shutil.rmtree(root/p)
for p in ['lib/khattati_catalog.dart','lib/plan_catalog_contract.dart','lib/plan_rules.dart','test/khattati_integration_test.dart','android/app/src/main/kotlin/com/school/teacherbell/KhattatiBridge.kt','android/app/src/main/kotlin/com/school/teacherbell/KhattatiReports.kt']:(root/p).unlink()
drop_lines('android/app/src/main/kotlin/com/school/teacherbell/MainActivity.kt',lambda l:'KhattatiBridge.register' in l)
drop_lines('pubspec.yaml',lambda l:'assets/khattati/' in l)
p='lib/main.dart';drop_lines(p,lambda l:('khattati' in l and 'const icons=' not in l));rep(p,",Section.khattati:'book'",'')
for p in ['lib/native_element_catalog.dart','lib/workspace_design_editor.dart','lib/advanced_forms_model.dart']:
 rep(p,"'khattati':'خطتي',",'')
rep('lib/native_actions.dart',"'khattati/open':'فتح خطتي',",'')
rep('lib/studio_cards.dart'," 'khattati': Color(0xff168391),",'')
for p in ['lib/section_control.dart','modules/card_settings/lib/function_config.dart']:
 drop_lines(p,lambda l:l.lstrip().startswith("'khattati'"))
rep('lib/section_control.dart',"['stages','grades','books']","['stages','grades']")
rep('modules/card_settings/lib/function_config.dart',"'books':'الكتب',",'')
p='lib/shared_local_functional_contract.dart';s=read(p);s=re.sub(r'^  static const searchDefaults.*\n','',s,flags=re.M);s=re.sub(r"      case 'khattati':\n[^\n]+\n",'',s);start=s.index('  static String normalizeSearch(');end=s.index('  static bell.PlannerState bellState(',start);write(p,s[:start]+s[end:])
# Old Manager documents can still be imported: discard only retired paths.
p='lib/design_contract.dart';rep(p,"import 'plan_rules.dart';\n",'');rep(p,"'khattati',",'');s=read(p);start=s.index('  /// Migration of the published');end=s.index('  /// Explicit drawer',start)
s=s[:start]+'''  /// Strip retired planner routes and the removed home book-preview control.
  /// Preserve all other cards and their original order, including custom pages.
  static void migrateLegacy(Map document) {
    final removed=<Object?>{};
    void migrate(dynamic values) {
      if(values is! List)return;
      values.removeWhere((row){
        if(row is! Map)return false;
        final retired=row['target']=='khattati'||row['id']=='khattati'||(row['id']!='schedule'&&row['title'] is String&&(row['title'] as String).trim()=='خطتي');
        if(retired)removed.add(row['id']);
        return retired;
      });
    }
    migrate(document['cards']);
    final sections=document['sections'];
    if(sections is Map){
      sections.remove('khattati');
      for(final entry in sections.entries){if(entry.value is Map){final section=entry.value as Map;migrate(section['cards']);if(entry.key=='library'){section.remove('books');final functions=section['functions'];if(functions is Map)functions.remove('books');}}}
    }
    final appearance=document['appearancePreview'];if(appearance is Map)appearance.remove('khattati');
    final elements=document['elementAppearance'];if(elements is Map)elements.removeWhere((id,_)=>id is String&&(id.startsWith('native/khattati/')||id=='native/library/library-user-user_library_app/GridView-001'));
    final origins=document['appearanceOrigins'];if(origins is Map)origins.removeWhere((id,_)=>removed.contains(id)||id=='khattati');
    final cards=document['cards'];
    if(removed.isNotEmpty&&cards is List&&!cards.whereType<Map>().any((r)=>r['visible']==true)){
      final existing=cards.whereType<Map>().where((r)=>r['id']=='schedule').firstOrNull;
      if(existing!=null&&existing['target']=='schedule'){existing['visible']=true;existing['drawer']=true;}
      else if(existing==null){cards.add({'id':'schedule','title':'جدولي','description':'','icon':'calendar','color':'#176e54','target':'schedule','visible':true,'drawer':true});}
    }
  }
'''+s[end:];write(p,s)
rep(p,"if(e.key=='khattati')PlanRules.read(v['planRules']);else if(v['planRules']!=null)throw const FormatException('قواعد خطتي خارج قسمها');", "if(v['planRules']!=null)throw const FormatException('قواعد قسم متوقف غير مدعومة');")
p='lib/unified_design_settings.dart';rep(p,'final document=Map<String,dynamic>.from(decoded);','final document=Map<String,dynamic>.from(decoded);\n    DesignContract.migrateLegacy(document);')
# Preserve legacy saved user preferences as inert backup data; remove executable planner dependencies.
p='lib/school_backup.dart';drop_lines(p,lambda l:"import 'khattati/" in l or 'customPrefs.containsKey(plannerStateKey)' in l)
# Remove only retired native links from legacy workspace documents, not forms or records.
p='lib/advanced_forms_model.dart';rep(p,"final pages=maps(d['pages']);","final pages=maps(d['pages']);\n    for(final p in pages){final links=p['links'];if(links is List)links.removeWhere((l)=>l is Map&&((l['kind']=='native'&&l['target']=='khattati')||(l['kind']=='action'&&l['target']=='khattati/open')));}")
# Fix references in structural checks and replace retired-component tests with migration assertions.
p='ci/check_dart_syntax_shape.py';rep(p,",'khattati_catalog.dart'",'');rep(p,",'lib/plan_catalog_contract.dart'",'');drop_lines(p,lambda l:"Path('lib/khattati')" in l)
rep('ci/check_native_element_catalog.py',"'khattati',",'');rep('ci/check_native_element_catalog.py','All eight native sections','All seven native sections')
p='test/design_contract_test.dart';s=read(p);start=s.index(" test('hidden unlinked draft");end=s.index(" test('external APK",start);s=s[:start]+" test('hidden draft and valid native route are independent',(){final data=make();(data['cards'] as List).add({'id':'draft','title':'مسودة','description':'','icon':'book','color':'#ffbb00','target':'none','visible':false});expect(DesignContract.parse(jsonEncode(data)),isA<Map>());(data['cards'] as List).last['target']='questions';(data['cards'] as List).last['visible']=true;expect(DesignContract.parse(jsonEncode(data))['cards'].length,2);});\n"+s[end:];start=s.index(" test('published legacy Khattati");s=s[:start]+''' test('retired planner cannot reappear from published settings or nested cards',(){
   final d=make();
   Map<String,dynamic> legacy(String id,String target)=>{'id':id,'title':'خطتي','description':'','icon':'folder','color':'#22977e','target':target,'visible':true};
   (d['cards'] as List).add(legacy('old_plan','khattati'));
   d['sections']['library']['cards']=[legacy('nested-legacy','schedule')];
   d['sections']['library']['functions']={'books':{'enabled':true}};
   d['sections']['khattati']={'cards':[]};
   d['appearancePreview']={'khattati':{'card':{'background':'#123456'}}};
   final parsed=DesignContract.parse(jsonEncode(d));
   expect((parsed['cards'] as List).length,1);expect(parsed['sections']['library']['cards'],isEmpty);
   expect(parsed['sections']['library']['functions'],isEmpty);expect(parsed['sections'].containsKey('khattati'),false);
   expect(parsed['appearancePreview'],isEmpty);
 });
}
''';write(p,s)
p='test/functional_contract_test.dart';drop_lines(p,lambda l:'plan_catalog_contract.dart' in l or "test('public plan catalog" in l)
p='test/integration_audit_test.dart';rep(p,"'khattati',",'',2);drop_lines(p,lambda l:"test('planner search" in l or "import 'package:madrasati/shared_local_functional_contract.dart'" in l)
# Fix remaining mixed imports in tests that use unified configuration fixtures.
for f in (root/'test').rglob('*.dart'):
 s=f.read_text();s2=s.replace("import '../lib/unified_design_settings.dart';","import 'package:madrasati/unified_design_settings.dart';").replace("import '../lib/backup_cipher.dart';","import 'package:madrasati/backup_cipher.dart';")
 if s2!=s:f.write_text(s2)
# Render Arabic text with Flutter's shaping and bidi, rather than TeX math glyphs.
# Keep the original TeX input and image capture path for PDF/Word exports.
p='lib/asilati/tools.dart';rep(p,"import 'data.dart';","import 'data.dart';\nimport 'arabic_math.dart';")
rep(p,"=>Math.tex(s.isEmpty?'x^2+y^2=z^2':s,textStyle:TextStyle(fontSize:size,color:Colors.black),onErrorFallback:(_)=>", "=>arabicAwareFormula(s.isEmpty?'x^2+y^2=z^2':s,size:size,onError:()=>")
rep(p,"return Math.tex(rendered,textStyle:const TextStyle(fontSize:24,color:Colors.black),onErrorFallback:(_){", "return arabicAwareFormula(rendered,size:24,onError:(){")
rep(p,"import 'package:flutter_math_fork/flutter_math.dart';\n",'')
# Place units on the correct side, with Arabic shaping and explicit numerator/denominator.
write('lib/asilati/arabic_math.dart',r'''import 'package:flutter/material.dart';
import 'package:flutter_math_fork/flutter_math.dart';
import 'package:madrasati_cards/native_element.dart';

final _arabic=RegExp(r'[\u0600-\u06ff\u0750-\u077f\u08a0-\u08ff]');
final _letters=RegExp(r'[\u0621-\u063a\u0641-\u064a\u0671-\u06d3]');
String spacedArabicQuantity(String source)=>source.replaceAllMapped(
  RegExp(r'([0-9٠-٩۰-۹])([\u0621-\u063a\u0641-\u064a\u0671-\u06d3])'),(m)=>'${m[1]} ${m[2]}');

/// Use the original TeX engine for ordinary math and chemistry. For Arabic
/// operands, build fractions out of shaped RTL text and mathematical widgets.
Widget arabicAwareFormula(String source,{required double size,required Widget Function() onError}){
  Widget math(String text,double font)=>Math.tex(text,textStyle:TextStyle(fontSize:font,color:Colors.black),onErrorFallback:(_)=>onError());
  if(!_arabic.hasMatch(source))return math(source,size);
  ({String body,int end}) group(String text,int start){
    while(start<text.length&&text[start].trim().isEmpty){start++;}
    if(start>=text.length||text[start]!='{')throw const FormatException('group');
    var depth=1;
    for(var i=start+1;i<text.length;i++){
      if(text.codeUnitAt(i)==92){i++;continue;}
      if(text[i]=='{')depth++;if(text[i]=='}'&&--depth==0)return(body:text.substring(start+1,i),end:i+1);
    }
    throw const FormatException('unbalanced group');
  }
  Widget shaped(String text,double font)=>NativeElement.visual('native/questions/arabic_math/Text-001',Text(spacedArabicQuantity(text.trim()),textDirection:_letters.hasMatch(text)?TextDirection.rtl:TextDirection.ltr,style:TextStyle(fontSize:font,color:Colors.black),textAlign:TextAlign.center,softWrap:false));
  Widget render(String text,double font,int depth){
    if(depth>12)throw const FormatException('nested formula');
    if(text.trim().isEmpty)throw const FormatException('empty formula');
    if(!_arabic.hasMatch(text))return math(text,font);
    final children=<Widget>[];
    var i=0;
    while(i<text.length){
      if(text.startsWith(r'\frac',i)||text.startsWith(r'\dfrac',i)||text.startsWith(r'\tfrac',i)){
        final start=i+(text.startsWith(r'\frac',i)?5:6);
        final a=group(text,start),b=group(text,a.end);i=b.end;
        children.add(NativeElement.visual('native/questions/arabic_math/Container-001',Container(key:const ValueKey('arabic-math-fraction'),padding:const EdgeInsets.symmetric(horizontal:3),child:IntrinsicWidth(child:Column(mainAxisSize:MainAxisSize.min,crossAxisAlignment:CrossAxisAlignment.stretch,children:[
          Center(child:render(a.body,font,depth+1)),
          const SizedBox(height:4),
          const SizedBox(height:1.4,child:ColoredBox(color:Colors.black)),
          const SizedBox(height:4),
          Center(child:render(b.body,font,depth+1)),
        ])))));
        continue;
      }
      if(text.startsWith(r'\text',i)||text.startsWith(r'\mathrm',i)){
        final a=group(text,i+(text.startsWith(r'\text',i)?5:7));children.add(shaped(a.body,font));i=a.end;continue;
      }
      if(text[i]=='{'){final a=group(text,i);children.add(render(a.body,font,depth+1));i=a.end;continue;}
      final start=i;
      while(i<text.length&&!text.startsWith(r'\frac',i)&&!text.startsWith(r'\dfrac',i)&&!text.startsWith(r'\tfrac',i)&&!text.startsWith(r'\text',i)&&!text.startsWith(r'\mathrm',i)&&text[i]!='{'){i++;}
      if(i==start)throw const FormatException('invalid token');
      final run=text.substring(start,i).trim();if(run.isEmpty)continue;
      if(_arabic.hasMatch(run)){
        // A quantity is one bidi text run; operators keep their original order.
        final tokens=run.split(RegExp(r'(?=[+−\-×÷=<>])|(?<=[+−\-×÷=<>])'));
        for(final token in tokens.where((v)=>v.trim().isNotEmpty)){
          children.add(_arabic.hasMatch(token)?shaped(token,font):math(token,font));
        }
      }else{children.add(math(run,font));}
    }
    if(children.isEmpty)throw const FormatException('empty expression');
    return children.length==1?children.single:Row(mainAxisSize:MainAxisSize.min,textDirection:TextDirection.ltr,children:children);
  }
  try{return render(source,size,0);}on FormatException{return onError();}
}
'''.replace("final _units=RegExp(r'[\\u0621-\\u063a\\u0641-\\u064a\\u0671-\\u06d3]');\n",''))
# Use RTL text in the structured numerator/denominator fields; TeX source stays LTR.
rep('lib/asilati/science_patterns.dart','controller:values[i],textDirection:TextDirection.ltr,','controller:values[i],textDirection:TextDirection.rtl,')
write('test/asilati/arabic_math_test.dart',r'''import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:madrasati/asilati/arabic_math.dart';
void main(){
  testWidgets('Arabic quantity fraction shapes text and preserves numerator above denominator',(tester) async {
    var errors=0;
    await tester.pumpWidget(MaterialApp(home:Scaffold(body:Center(child:arabicAwareFormula(r'\frac{٦كم}{٢٠ ساعة}',size:24,onError:(){errors++;return const Text('error');})))));
    expect(errors,0);expect(find.text('٦ كم'),findsOneWidget);expect(find.text('٢٠ ساعة'),findsOneWidget);
    expect(tester.widget<Text>(find.text('٦ كم')).textDirection,TextDirection.rtl);
    expect(tester.widget<Text>(find.text('٢٠ ساعة')).textDirection,TextDirection.rtl);
    expect(tester.getCenter(find.text('٦ كم')).dy,lessThan(tester.getCenter(find.text('٢٠ ساعة')).dy));
    expect(tester.takeException(),isNull);
  });
  testWidgets('ordinary TeX and chemistry keep the mathematical renderer',(tester)async{
    await tester.pumpWidget(MaterialApp(home:Scaffold(body:arabicAwareFormula(r'\frac{1}{2}+x^2',size:24,onError:()=>const Text('error')))));
    expect(find.text('error'),findsNothing);expect(tester.takeException(),isNull);
  });
}
''')
# Update catalog only for deleted features and new Arabic rendering nodes.
p='assets/native_element_catalog.json';doc=json.loads(read(p));rows=[r for r in doc['elements'] if r['scope']!='khattati' and r['id'] not in removed_ids];
for kind in ['Text','Container']:
 rows.append({'id':f'native/questions/arabic_math/{kind}-001','scope':'questions','kind':kind,'file':'lib/asilati/arabic_math.dart','label':'معادلة عربية','status':'bound','visualBinding':True})
doc['elements']=rows;write(p,json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
visual=sum(bool(r.get('visualBinding')) for r in rows);typed=sum(bool(r.get('contentBinding')) for r in rows)
p='test/native_element_catalog_test.dart';rep(p,'all eight native sections','all seven native sections');rep(p,'greaterThan(4800)',f'greaterThanOrEqualTo({visual})');rep(p,'greaterThan(250)',f'greaterThanOrEqualTo({typed})')
print('R18 patch applied; source catalog:',len(rows),visual,typed)

p='ci/check_source.py';s=read(p);s+="\nassert 'كتب الصف' not in lib_home.split('List<Widget> _searchResults()',1)[0]\nassert not (ROOT / 'lib/khattati').exists() and not (ROOT / 'assets/khattati').exists()\nassert 'Section.khattati' not in main\nassert 'KhattatiBridge.register' not in read('android/app/src/main/kotlin/com/school/teacherbell/MainActivity.kt')\nprint('Curriculum home book preview removed; standalone planner removed from embedded application.')\n";write(p,s)
rep('lib/workspace_design_editor.dart',"['hero','downloads','review','search','grades','books','stages']","['hero','downloads','review','search','grades','stages']")
# Use a single library URI in all app tests to prevent duplicate Dart types.
for f in (root/'test').rglob('*.dart'):
 s=f.read_text(encoding='utf-8');t=re.sub(r"(?m)^import ['\"](?:\.\./)+lib/([^'\"]+)['\"]",r"import 'package:madrasati/\1'",s)
 if t!=s:f.write_text(t,encoding='utf-8')
# Update bundled copy of CI as well; the remote workflow retains all other tests.
p='.github/workflows/build-madrasati-android.yml';rep(p,'test/managed_rules_test.dart test/khattati_integration_test.dart','test/managed_rules_test.dart test/design_contract_test.dart test/asilati/arabic_math_test.dart')
p='ci/check_dart_syntax_shape.py';rep(p,'FILES = list(dict.fromkeys(FILES))',"FILES += [Path('test/asilati/arabic_math_test.dart')]\nFILES = list(dict.fromkeys(FILES))")
