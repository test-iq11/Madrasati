import 'package:flutter_test/flutter_test.dart';
import '../lib/manager_row_workflow.dart';
import '../lib/custom_page_contract.dart';
void main(){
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

  test('nested Manager groups and negation work; missing values do not bypass conditions',(){
    final p={'fields':[{'id':'score','type':'number','visible':true},{'id':'factor','type':'number','visible':true}],
      'beforeSaveWorkflow':[{'action':'set','target':'score','value':'100','mode':'all','conditions':[
        {'mode':'all','negate':true,'conditions':[{'field':'score','op':'gt','value':'50'},{'field':'factor','op':'gt','value':'1'}]}
      ]}]};
    expect(ManagerRowWorkflow.run(p,{'score':70,'factor':2},event:'create').values['score'],70);
    expect(ManagerRowWorkflow.run(p,{'score':20,'factor':2},event:'create').values['score'],100);
    expect(ManagerRowWorkflow.run(p,{'score':70},event:'create').values['score'],70);
    final invalid={'fields':p['fields'],'beforeSaveWorkflow':[{'action':'notice','message':'test','mode':'all','conditions':[{'mode':'any','conditions':[]}]}]};
    expect(()=>ManagerRowWorkflow.validate(invalid),throwsFormatException);
  });
}
