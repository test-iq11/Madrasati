import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import '../lib/manager_appearance.dart';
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
}
