import 'dart:convert';
import 'package:flutter/material.dart';
import 'manager_appearance.dart';

/// Read-only runtime for the visual subset of Manager's native element contract.
/// The original widget and its callbacks remain mounted. No remote code executes.
class StudioRuntime {
  static const colors={'background','foreground','border','gradient','shadow'};
  static const bounds=<String,List<double>>{
    'radius':[0,36],'font':[12,24],'padding':[0,16],'borderWidth':[0,6],
    'blur':[0,40],'offset':[-30,30],'angle':[0,360],
    'height':[44,480],'width':[80,600],'iconSize':[16,48],'margin':[0,24],'elevation':[0,12],
  };
  static final _id=RegExp(r'^native/[A-Za-z0-9_:/-]{1,85}$');
  static final _color=RegExp(r'^#[0-9a-fA-F]{6}$');
  static String roleId(String scope,String kind,String label){
    var hash=0x811c9dc5;
    for(final unit in label.codeUnits){hash=((hash^unit)*0x01000193)&0xffffffff;}
    return 'native/$scope/$kind/${hash.toRadixString(16)}';
  }
  static Map<String,dynamic> read(Object? raw) {
    if(raw==null)return {};
    if(raw is! Map || raw.length>600)throw const FormatException('تجاوز عدد عناصر التصميم الحد المسموح');
    final result=<String,dynamic>{};
    for(final e in raw.entries){
      if(e.key is! String||e.value is! Map)throw const FormatException('تعريف عنصر غير صالح');
      final id=e.key as String;
      if(id.isEmpty||id.length>100||(id.startsWith('native/')&&!_id.hasMatch(id)))throw const FormatException('معرف عنصر غير صالح');
      final style=<String,dynamic>{};
      for(final p in (e.value as Map).entries){
        final key=p.key,value=p.value;
        if(colors.contains(key)){
          if(value is! String||!_color.hasMatch(value))throw const FormatException('لون غير صالح');
          style[key as String]=value;
        } else if(bounds.containsKey(key)){
          final range=bounds[key]!;
          if(value is! num||!value.isFinite||value<range[0]||value>range[1])throw const FormatException('قيمة تصميم غير صالحة');
          style[key as String]=value;
        } else if(key=='family'){
          if(!ManagerAppearance.families.contains(value))throw const FormatException('خط غير مدعوم');
          style['family']=value;
        }
        // Action sequences and redirects require explicit native adapters.
        // Never execute them as arbitrary code or change original callbacks.
      }
      result[e.key as String]=style;
    }
    return result;
  }
  static Color? color(Object? v)=>v is String&&_color.hasMatch(v)?Color(0xff000000|int.parse(v.substring(1),radix:16)):null;
}
class StudioScope extends InheritedWidget {
  const StudioScope({super.key,required this.styles,this.appearance=const {},required super.child});
  final Map<String,dynamic> styles,appearance;
  static Map<String,dynamic> profile(BuildContext context)=>context.dependOnInheritedWidgetOfExactType<StudioScope>()?.appearance??const {};
  static ThemeData theme(BuildContext context,ThemeData base,String scope)=>ManagerAppearance.theme(base,profile(context),scope);
  static Map<String,dynamic> style(BuildContext context,String id){
    final value=context.dependOnInheritedWidgetOfExactType<StudioScope>()?.styles[id];
    return value is Map?Map<String,dynamic>.from(value):const {};
  }
  @override bool updateShouldNotify(StudioScope oldWidget)=>jsonEncode(styles)!=jsonEncode(oldWidget.styles)||jsonEncode(appearance)!=jsonEncode(oldWidget.appearance);
}
class StudioElement extends StatelessWidget {
  const StudioElement({super.key,required this.id,this.scope,required this.child});
  final String id;
  final String? scope;
  final Widget child;
  @override Widget build(BuildContext context){
    final s=<String,dynamic>{if(scope!=null)...ManagerAppearance.component(StudioScope.profile(context),scope!,'card'),...StudioScope.style(context,id)};
    // Keep a stable widget tree when a configuration changes, preserving form state.
    final base=Theme.of(context), media=MediaQuery.maybeOf(context);
    final bg=StudioRuntime.color(s['background']), fg=StudioRuntime.color(s['foreground']),
      border=StudioRuntime.color(s['border']), gradient=StudioRuntime.color(s['gradient']), shadow=StudioRuntime.color(s['shadow']);
    final radius=(s['radius'] as num?)?.toDouble(), font=(s['font'] as num?)?.toDouble(),
      padding=(s['padding'] as num?)?.toDouble()??0, width=(s['borderWidth'] as num?)?.toDouble()??1;
    final iconSize=(s['iconSize'] as num?)?.toDouble(), margin=(s['margin'] as num?)?.toDouble()??0;
    final family=s['family']=='system'?null:s['family'] as String?;
    final r=BorderRadius.circular(radius??16);
    final line=border==null?BorderSide.none:BorderSide(color:border,width:width);
    final shape=radius==null&&border==null?null:RoundedRectangleBorder(borderRadius:r,side:line);
    final inputBorder=shape==null?null:OutlineInputBorder(borderRadius:r,borderSide:border==null?BorderSide(color:base.colorScheme.outline):line);
    ButtonStyle button(ButtonStyle? previous,{bool filled=false}) {
      return (previous??const ButtonStyle()).merge(ButtonStyle(
        foregroundColor:fg==null?null:WidgetStateProperty.resolveWith<Color?>((states)=>states.contains(WidgetState.disabled)?null:fg),
        backgroundColor:bg==null||!filled?null:WidgetStateProperty.resolveWith<Color?>((states)=>states.contains(WidgetState.disabled)?null:bg),
        shape:shape==null?null:WidgetStatePropertyAll<OutlinedBorder>(shape),
        side:border==null?null:WidgetStatePropertyAll(line),
      ));
    }
    final styled=s.isEmpty?base:base.copyWith(
      iconTheme:base.iconTheme.copyWith(color:fg,size:iconSize),
      textTheme:fg==null&&family==null?base.textTheme:base.textTheme.apply(bodyColor:fg,displayColor:fg,fontFamily:family),
      colorScheme:fg==null?base.colorScheme:base.colorScheme.copyWith(primary:fg),
      cardTheme:base.cardTheme.copyWith(color:bg,shape:shape),
      listTileTheme:base.listTileTheme.copyWith(tileColor:bg,shape:shape,iconColor:fg,textColor:fg),
      inputDecorationTheme:base.inputDecorationTheme.copyWith(filled:bg==null?null:true,fillColor:bg,border:inputBorder,enabledBorder:inputBorder,focusedBorder:inputBorder),
      filledButtonTheme:FilledButtonThemeData(style:button(base.filledButtonTheme.style,filled:true)),
      elevatedButtonTheme:ElevatedButtonThemeData(style:button(base.elevatedButtonTheme.style,filled:true)),
      outlinedButtonTheme:OutlinedButtonThemeData(style:button(base.outlinedButtonTheme.style)),
      textButtonTheme:TextButtonThemeData(style:button(base.textButtonTheme.style)),
    );
    final deco=BoxDecoration(
      color:gradient==null?bg:null,borderRadius:r,
      gradient:gradient==null?null:LinearGradient(
        begin:AlignmentDirectional.topStart,end:AlignmentDirectional.bottomEnd,
        colors:[bg??base.colorScheme.surface,gradient],
        transform:GradientRotation(((s['angle'] as num?)?.toDouble()??0)*3.141592653589793/180)),
      boxShadow:shadow==null?null:[BoxShadow(color:shadow,blurRadius:(s['blur'] as num?)?.toDouble()??4,offset:Offset(0,(s['offset'] as num?)?.toDouble()??2))],
    );
    final content=Theme(data:styled,child:media==null?child:MediaQuery(data:media.copyWith(textScaler:font==null?media.textScaler:TextScaler.linear(media.textScaler.scale(14)/14*font/14)),child:child));
    return Padding(padding:EdgeInsets.all(margin),child:SizedBox(width:(s['width'] as num?)?.toDouble(),height:(s['height'] as num?)?.toDouble(),child:Stack(fit:StackFit.passthrough,children:[
      Positioned.fill(child:IgnorePointer(child:DecoratedBox(decoration:deco))),
      Padding(padding:EdgeInsets.all(padding),child:content),
      if(border!=null)Positioned.fill(child:IgnorePointer(child:DecoratedBox(decoration:BoxDecoration(borderRadius:r,border:Border.all(color:border,width:width))))),
    ])));
  }
}
