import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import '../lib/manager_appearance.dart';
import '../lib/manager_row_workflow.dart';
import '../lib/custom_page_contract.dart';
import '../lib/manager_local_design.dart';

Map<String,dynamic> fixture()=>{'schema':1,'cards':[
  {'id':'schedule','title':'جدولي','description':'','color':'#123456','icon':'calendar','visible':true,'target':'schedule','drawer':true,'drawerOrder':10},
  {'id':'records','title':'سجلي','description':'','color':'#123456','icon':'users','visible':true,'target':'records','drawer':true,'drawerOrder':2},
], 'options':{'hero':true,'day':true,'metrics':true,'shortcuts':true,'descriptions':true,'decoration':true,'compact':false,'radius':20},'sections':{},'customPages':{}};
void main(){
  test('legacy file retains cards; independent drawer ordering',(){
    final d=ManagerLocalDesign.parse(jsonEncode(fixture()));
    expect(d.cards.map((e)=>e['id']),['schedule','records']);
    expect(d.drawerCards.map((e)=>e['id']),['records','schedule']);
  });
  test('invalid order and unsupported runtime features reject import',(){
    final d=fixture();(d['cards'] as List).first['drawerOrder']=-1;
    expect(()=>ManagerLocalDesign.parse(jsonEncode(d)),throwsFormatException);
    final e=fixture();e['elementAppearance']={'native/records/site/1':{'radius':10}};
    expect(()=>ManagerLocalDesign.parse(jsonEncode(e)),throwsFormatException);
    final f=fixture();f['sections']={'schedule':{'scheduleRules':{'periods':5}}};
    expect(()=>ManagerLocalDesign.parse(jsonEncode(f)),throwsFormatException);
  });
  testWidgets('applies real button theme without replacing its callback',(tester)async{
    final raw=fixture();raw['appearancePreview']={'home':{'button':{'background':'#123456','radius':8,'height':52}}};
    final d=ManagerLocalDesign.parse(jsonEncode(raw));
    final theme=ManagerAppearance.apply(ThemeData(),d.appearance,'home');
    int calls=0;
    await tester.pumpWidget(MaterialApp(theme:theme,home:Scaffold(body:FilledButton(onPressed:()=>calls++,child:const Text('حفظ')))));
    expect(theme.filledButtonTheme.style!.backgroundColor!.resolve({}),const Color(0xff123456));
    await tester.tap(find.text('حفظ'));expect(calls,1);
    expect(()=>ManagerAppearance.read({'home':{'card':{'gradient':'#ffffff'}}}),throwsFormatException);
  });
  test('real custom page contract accepts bounded create/update workflows',(){
    final page=<String,dynamic>{
      'id':'grades','title':'درجات','description':'','add':true,'edit':true,'delete':true,'search':true,'export':true,'addLabel':'إضافة','saveLabel':'حفظ',
      'fields':[{'id':'score','label':'الدرجة','type':'number','required':true,'visible':true},
      {'id':'factor','label':'النسبة','type':'number','required':true,'visible':true}],
      'beforeSaveWorkflow':[
        {'action':'percent','target':'score','source':'factor','mode':'all','conditions':[],'event':'create'},
        {'action':'round','target':'score','value':'0','mode':'all','conditions':[],'event':'create'},
        {'action':'block','message':'درجة غير صالحة','mode':'all','conditions':[{'field':'score','op':'gt','value':'100'}]},
      ],
    };
    CustomPageContract.validate(page);
    final raw=<String,dynamic>{'score':75,'factor':50};
    final result=ManagerRowWorkflow.run(page,raw,event:'create');
    expect(result.values['score'],38);
    expect(raw['score'],75);
    expect(ManagerRowWorkflow.run(page,raw,event:'update').values['score'],75);
    expect(()=>ManagerRowWorkflow.run(page,{'score':101,'factor':100},event:'update'),throwsFormatException);
    CustomPageContract.validateValues(page,result.values);
    (page['fields'] as List)[1]['visible']=false;
    expect(()=>CustomPageContract.validate(page),throwsFormatException);
  });
  test('invalid division leaves original record unchanged',(){
    final page={'fields':[{'id':'score','type':'number','visible':true},{'id':'factor','type':'number','visible':true}],
      'beforeSaveWorkflow':[{'action':'add','target':'score','value':'10','mode':'all','conditions':[]},
        {'action':'divide','target':'score','source':'factor','mode':'all','conditions':[]}]};
    final raw=<String,dynamic>{'score':20,'factor':0};
    expect(()=>ManagerRowWorkflow.run(page,raw,event:'update'),throwsFormatException);
    expect(raw['score'],20);
  });

}
