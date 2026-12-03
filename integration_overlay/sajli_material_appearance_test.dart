import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:madrasati_cards/studio_runtime.dart' show StudioScope;
import '../lib/studio_material_appearance.dart';

void main(){
  test('Sajli native theme retains its own Material UI type and default theme',(){
    final base=ThemeData.light();
    expect(identical(SajliManagerAppearance.theme(base,{},'records'),base),isTrue);
    final configured=SajliManagerAppearance.theme(base,{
      'records':{'input':{'background':'#AABBCC','radius':12},'button':{'background':'#123456'},'appBar':{'background':'#654321'}}
    },'records');
    expect(configured.inputDecorationTheme.fillColor,const Color(0xffaabbcc));
    expect(configured.filledButtonTheme.style?.backgroundColor?.resolve({}),const Color(0xff123456));
    expect(configured.appBarTheme.backgroundColor,const Color(0xff654321));
  });
  testWidgets('Sajli native element receives individual style and preserves real callback',(tester)async{
    var tapped=0;
    await tester.pumpWidget(StudioScope(styles:const {'native/records/profile':{'background':'#123456'}},
      child:MaterialApp(home:Scaffold(body:SajliStudioElement(id:'native/records/profile',
        child:FilledButton(onPressed:()=>tapped++,child:const Text('profile')))))));
    final ctx=tester.element(find.byType(FilledButton));
    expect(Theme.of(ctx).filledButtonTheme.style?.backgroundColor?.resolve({}),const Color(0xff123456));
    await tester.tap(find.text('profile'));
    expect(tapped,1);
  });
}
