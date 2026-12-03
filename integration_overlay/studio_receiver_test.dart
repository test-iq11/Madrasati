import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:madrasati_cards/studio_runtime.dart';

void main(){
  test('shared native role ids use the exact Manager FNV algorithm',(){
    expect(StudioRuntime.roleId('questions','field','abc'),'native/questions/field/1a47e90b');
  });
  test('invalid visual settings fail closed',(){
    expect(()=>StudioRuntime.read({'native/questions/field/a':{'font':99}}),throwsFormatException);
    expect(()=>StudioRuntime.read({'native/questions/field/a':{'background':'invalid'}}),throwsFormatException);
    expect(StudioRuntime.read({'native/questions/field/a':{'font':18,'actions':[{'action':'unknown'}]}})['native/questions/field/a'],{'font':18});
  });
  testWidgets('styling keeps original action and field state across changes',(tester) async{
    var count=0;
    final styles=ValueNotifier<Map<String,dynamic>>({});
    addTearDown(styles.dispose);
    await tester.pumpWidget(MaterialApp(home:ValueListenableBuilder<Map<String,dynamic>>(
      valueListenable:styles,builder:(_,value,child)=>StudioScope(styles:value,child:child!),
      child:Scaffold(body:Column(children:[
        StudioElement(id:'native/questions/field/a',child:TextFormField()),
        StudioElement(id:'native/questions/action/b',child:FilledButton(onPressed:()=>count++,child:const Text('Save'))),
      ])),
    )));
    await tester.enterText(find.byType(TextFormField),'test record');
    styles.value=StudioRuntime.read({'native/questions/field/a':{'background':'#176B59','font':18},'native/questions/action/b':{'foreground':'#FFFFFF','background':'#176B59','border':'#176B59'}});
    await tester.pump();
    expect(find.text('test record'),findsOneWidget);
    await tester.tap(find.text('Save'));
    expect(count,1);
    expect(tester.takeException(),isNull);
  });
}
