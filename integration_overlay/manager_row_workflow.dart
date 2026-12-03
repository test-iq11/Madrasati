/// Bounded record-save automation for the existing native custom-page store.
/// No evaluation of code, network access, or direct database operations.
class ManagerRowWorkflow {
  static const key='beforeSaveWorkflow';
  static const arithmetic={'add','subtract','multiply','divide','percent','round'};
  static const actions={'set','copy','add','subtract','multiply','divide','percent','round','notice','block'};
  static const comparisons={'eq','ne','gt','ge','lt','le','empty','present'};
  static Never fail(String message)=>throw FormatException(message);
  static bool empty(Object? v)=>v==null||v is String&&v.trim().isEmpty;
  static Map<String,Map> fields(Map page)=>{
    for(final f in (page['fields'] as List).whereType<Map>())
      if(f['visible']==true) f['id'] as String:f,
  };
  static String normalize(String s)=>s.trim().replaceAllMapped(RegExp(r'[٠-٩۰-۹]'),(m){
    final n=m[0]!.codeUnitAt(0);return (n>=0x06f0?n-0x06f0:n-0x0660).toString();
  }).replaceAll('٫','.');
  static Object literal(Map f,Object? v){
    if(v is! String||v.length>4000)fail('قيمة غير صالحة في قاعدة الحفظ');
    switch(f['type']){
      case 'number':
        final n=num.tryParse(normalize(v));if(n==null||!n.isFinite)fail('القيمة العددية غير صالحة');return n;
      case 'check':
        if(v=='true'||v=='نعم')return true;
        if(v=='false'||v=='لا')return false;
        fail('قيمة منطقية غير صالحة');
      case 'choice':
        if(!(f['options'] as List).contains(v))fail('اختيار غير مسجل');return v;
      case 'date':
        final d=DateTime.tryParse(v);
        if(!RegExp(r'^\d{4}-\d{2}-\d{2}$').hasMatch(v)||d==null||d.toIso8601String().substring(0,10)!=v)fail('تاريخ غير صالح');
        return v;
      default:return v;
    }
  }
  static List<Map> steps(Map page){
    final v=page[key];if(v==null)return [];
    if(v is! List||v.length>30||v.any((e)=>e is! Map))fail('خطوات غير صالحة');
    return v.cast<Map>();
  }
  static void validate(Map page){
    final fs=fields(page);
    var conditionCount=0;
    void validateCondition(Map raw,int depth){
      if(depth>5||++conditionCount>240)fail('تجاوزت الشروط الحد المسموح');
      if(raw.containsKey('conditions')){
        if(raw.keys.any((k)=>!{'mode','negate','conditions'}.contains(k))||!{'all','any'}.contains(raw['mode'])||(raw.containsKey('negate')&&raw['negate'] is! bool))fail('مجموعة شروط غير صالحة');
        final nested=raw['conditions'];
        if(nested is! List||nested.isEmpty||nested.length>8||nested.any((c)=>c is! Map))fail('مجموعة شروط فارغة أو كبيرة');
        for(final c in nested){validateCondition(c as Map,depth+1);}
        return;
      }
      if(raw.keys.any((k)=>!{'field','op','value','source'}.contains(k))||!fs.containsKey(raw['field'])||!comparisons.contains(raw['op']))fail('مرجع شرط غير صالح');
      final f=fs[raw['field']]!,op=raw['op'];
      if({'empty','present'}.contains(op)){
        if(raw.containsKey('source')||raw.containsKey('value'))fail('شرط الفراغ لا يحتاج قيمة');
        return;
      }
      if({'gt','ge','lt','le'}.contains(op)&&f['type']!='number')fail('المقارنة العددية تتطلب حقلاً رقمياً');
      if(raw['source']!=null){
        if(raw.containsKey('value')||fs[raw['source']]?['type']!=f['type'])fail('مصدر مقارنة غير صالح');
      }else{literal(f,raw['value']);}
    }
    void validateStep(Map s,{bool alternative=false}){
      if(s.keys.any((k)=>!{'action','target','source','value','message','mode','conditions','otherwise','event'}.contains(k))||!actions.contains(s['action'])||!{'all','any'}.contains(s['mode'])||!{'save','create','update'}.contains(s['event']??'save'))fail('خطوة حفظ غير مدعومة');
      final cs=s['conditions'];
      if(cs is! List||cs.length>8)fail('شروط غير صالحة');
      if(alternative&&(s.containsKey('otherwise')||cs.isNotEmpty||s['mode']!='all'||s.containsKey('event')))fail('إجراء بديل غير صالح');
      if(s.containsKey('otherwise')){
        final other=s['otherwise'];if(other is! Map||cs.isEmpty)fail('الإجراء البديل يحتاج شرطاً');
        validateStep(other,alternative:true);
      }
      for(final raw in cs){
        if(raw is! Map)fail('شرط غير صالح');
        validateCondition(raw,0);
      }
      final a=s['action'];
      if(a=='notice'||a=='block'){
        final message=s['message'];
        if(message is! String||message.trim().isEmpty||message.length>240)fail('رسالة غير صالحة');
        if(s.containsKey('target')||s.containsKey('source')||s.containsKey('value'))fail('إعداد رسالة غير صالح');
        return;
      }
      final f=fs[s['target']];
      if(f==null)fail('حقل الهدف غير ظاهر أو غير موجود');
      if(a=='copy'){
        if(s.containsKey('value')||fs[s['source']]?['type']!=f['type'])fail('النسخ يحتاج حقلين من النوع نفسه');
        return;
      }
      if(arithmetic.contains(a)&&f['type']!='number')fail('الحساب يحتاج حقلاً رقمياً');
      if(s.containsKey('source')){
        if(a=='round'||!arithmetic.contains(a)||s.containsKey('value')||fs[s['source']]?['type']!='number')fail('مصدر حساب غير صالح');
        return;
      }
      final x=literal(f,s['value']);
      if(a=='divide'&&x==0)fail('القسمة على صفر');
      if(a=='round'&&(x is! num||x<0||x>4||x!=x.round()))fail('التقريب من صفر إلى أربع منازل');
    }
    for(final s in steps(page)){validateStep(s);}
  }
  static ({Map<String,dynamic> values,List<String> notices}) run(Map page,Map<String,dynamic> original,{required String event}){
    if(!{'create','update'}.contains(event))fail('حدث غير صالح');
    validate(page);
    final fs=fields(page),values=Map<String,dynamic>.of(original),notices=<String>[];
    bool? group(List<bool?> results,String mode){
      if(results.isEmpty)return true;
      if(mode=='all')return results.contains(false)?false:results.contains(null)?null:true;
      return results.contains(true)?true:results.contains(null)?null:false;
    }
    bool? condition(Map c){
      if(c.containsKey('conditions')){
        final result=group((c['conditions'] as List).cast<Map>().map(condition).toList(),c['mode'] as String);
        return result==null?null:c['negate']==true?!result:result;
      }
      final x=values[c['field']],op=c['op'];
      if(op=='empty')return empty(x);if(op=='present')return !empty(x);
      final y=c.containsKey('source')?values[c['source']]:literal(fs[c['field']]!,c['value']);
      if(empty(x)||empty(y))return null;
      if(op=='eq')return x==y;if(op=='ne')return x!=y;
      if(x is! num||y is! num||!x.isFinite||!y.isFinite)return null;
      return switch(op){'gt'=>x>y,'ge'=>x>=y,'lt'=>x<y,'le'=>x<=y,_=>null};
    }
    for(final step in steps(page)){
      final trigger=step['event']??'save';
      if(trigger!='save'&&trigger!=event)continue;
      var s=step;
      final cs=(s['conditions'] as List).cast<Map>().map(condition).toList();
      final bool? applies=group(cs,s['mode'] as String);
      if(applies==null)continue;
      if(!applies){if(s['otherwise'] is! Map)continue;s=s['otherwise'] as Map;}
      final a=s['action'];
      if(a=='block')fail(s['message'] as String);
      if(a=='notice'){notices.add(s['message'] as String);continue;}
      final id=s['target'] as String,f=fs[id]!;
      if(a=='copy'){values[id]=values[s['source']];continue;}
      if(a=='set'){values[id]=literal(f,s['value']);continue;}
      final x=values[id],y=s.containsKey('source')?values[s['source']]:literal(f,s['value']);
      if(x is! num||y is! num||!x.isFinite||!y.isFinite)fail('أدخل قيماً رقمية صالحة قبل الحفظ');
      if(a=='divide'&&y==0)fail('القسمة على صفر');
      final result=switch(a){'add'=>x+y,'subtract'=>x-y,'multiply'=>x*y,'divide'=>x/y,'percent'=>x*y/100,'round'=>num.parse(x.toStringAsFixed(y.toInt())),_=>fail('عملية غير مدعومة')};
      if(!result.isFinite)fail('نتيجة حساب غير صالحة');
      values[id]=result;
    }
    return (values:values,notices:notices);
  }
}
