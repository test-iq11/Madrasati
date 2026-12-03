import 'dart:convert';
import 'dart:io';
import 'package:file_picker/file_picker.dart';
import 'admin_design.dart';

/// Local, reversible import. No access to school data or arbitrary code.
/// Reject advanced capabilities not yet implemented instead of silently
/// dropping them and presenting an inaccurate success result.
class ManagerLocalDesign {
  static const key='madrasati.admin.design.local.v1';
  static const maxBytes=262144;
  static const top={'schema','cards','options','sections','customPages','appearancePreview'};
  static const sectionKeys={'cards','functions','hero','downloads','review','search','grades','books','stages','native','columns','shape'};
  static const cardKeys={'id','title','description','color','icon','visible','target','drawer','drawerOrder','shape','page','package','url','sourceFile','versionCode','certificate'};
  static bool populated(Object? v)=>v!=null&&!(v is Map&&v.isEmpty)&&!(v is List&&v.isEmpty);
  static void allowed(Map row,Set<String> keys,String label){
    for(final entry in row.entries){
      if(!keys.contains(entry.key)&&populated(entry.value))throw FormatException('إعداد غير مدعوم في '+label+': '+entry.key.toString());
    }
  }
  static AdminDesign parse(String raw){
    if(utf8.encode(raw).length>maxBytes)throw const FormatException('ملف كبير');
    final doc=jsonDecode(raw);
    if(doc is! Map)throw const FormatException('ملف تصميم غير صالح');
    allowed(doc,top,'التصميم');
    // Custom pages may use the bounded save workflow, not arbitrary Studio
    // advanced forms, relationships, or executable metadata.
    void scan(Object? value){
      if(value is Map){
        for(final e in value.entries){
          if({'condition','formula','relations','rules','events','printTemplate','advancedForms','elementAppearance','actions'}.contains(e.key)&&populated(e.value)){
            throw FormatException('محرك غير مدعوم: '+e.key.toString());
          }
          scan(e.value);
        }
      }else if(value is List){for(final e in value)scan(e);}
    }
    scan(doc['customPages']);
    final options=doc['options'];
    if(options is Map)allowed(options,{'hero','day','metrics','shortcuts','descriptions','decoration','compact','radius'},'خيارات الرئيسية');
    void cards(Object? list){
      if(list is List){for(final row in list.whereType<Map>())allowed(row,cardKeys,'البطاقة');}
    }
    cards(doc['cards']);
    final sections=doc['sections'];
    if(sections is Map){for(final e in sections.entries){if(e.value is Map){final s=e.value as Map;allowed(s,sectionKeys,e.key.toString());cards(s['cards']);}}}
    return AdminDesign.parse(raw);
  }
  static Future<String?> pick() async{
    final result=await FilePicker.pickFiles(type:FileType.custom,allowedExtensions:['json']);
    if(result==null)return null;
    final file=result.files.single,path=file.path;
    if(file.size>maxBytes||path==null)throw const FormatException('ملف التصميم كبير أو تعذرت قراءته');
    final bytes=<int>[];
    await for(final chunk in File(path).openRead()){
      if(bytes.length+chunk.length>maxBytes)throw const FormatException('ملف التصميم كبير');
      bytes.addAll(chunk);
    }
    return utf8.decode(bytes);
  }
}
