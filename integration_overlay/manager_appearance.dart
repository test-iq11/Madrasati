import 'dart:convert';
import 'package:flutter/material.dart';

/// School runtime port of the Manager 2.1.14 appearance contract.
class ManagerAppearance {
  static final colorPattern=RegExp(r'^#[0-9a-fA-F]{6}
  static const key = 'appearancePreview';
  static const components = <String,String>{
    'button':'الأزرار','input':'حقول الإدخال','dropdown':'القوائم المنسدلة',
    'dialog':'النوافذ المنبثقة','appBar':'الشريط العلوي',
    'navigation':'الشريط السفلي','drawer':'القائمة الجانبية','typography':'الخطوط العامة','card':'البطاقات',
  };
  static const scopes = {'home','schedule','records','notifications','library','lists','questions','khattati','schoolTools'};
  static const fields = <String,Set<String>>{
    'button':{'background','foreground','radius','height','font','elevation','border','padding'},
    'input':{'background','foreground','radius','height','font','border','padding'},
    'dropdown':{'background','foreground','radius','height','font','border','elevation'},
    'dialog':{'background','foreground','radius','font','elevation','border'},
    'appBar':{'background','foreground','height','font','elevation','iconSize','center'},
    'navigation':{'background','foreground','accent','radius','height','font','elevation','iconSize','labels'},
    'drawer':{'background','foreground','accent','radius','width','font','elevation','iconSize','header','headerTitle','dense','padding','margin'},
    'typography':{'family','font'},
    'card':{'background','foreground','gradient','border','shadow','radius','height','width','font','iconSize','padding','margin','blur','offset','borderWidth','angle','family'},
  };
  static const ranges = <String,List<double>>{
    'radius':[0,36], 'height':[44,96], 'font':[12,24], 'elevation':[0,12],
    'iconSize':[16,48], 'width':[80,600], 'padding':[0,32], 'margin':[0,24], 'blur':[0,40], 'offset':[0,24], 'borderWidth':[0,6], 'angle':[0,360],
  };
  static const colors = {'background','foreground','accent','border','gradient','shadow'};
  static const families = {'system','sans-serif','serif','monospace'};
  static const flags = {'center','labels','header','dense'};
  static Map<String,dynamic> clone(Map value)=>Map<String,dynamic>.from(jsonDecode(jsonEncode(value)) as Map);
  static Map<String,dynamic> read(Object? raw){
    if(raw==null)return {};
    if(raw is! Map || raw.length>scopes.length)throw const FormatException('ملف مظهر غير صالح');
    for(final scope in raw.entries){
      if(!scopes.contains(scope.key)||scope.value is! Map)throw const FormatException('نطاق مظهر غير صالح');
      for(final component in (scope.value as Map).entries){
        final allowed=fields[component.key];
        if(allowed==null||component.value is! Map)throw const FormatException('عنصر مظهر غير صالح');
        for(final field in (component.value as Map).entries){
          final k=field.key,v=field.value;
          if(!allowed.contains(k))throw const FormatException('خاصية مظهر غير معروفة');
          final range=ranges[k];
          if(range!=null){if(v is! num||!v.isFinite||v<range.first||v>(component.key=='card'&&k=='height'?480:range.last)||(component.key=='drawer'&&k=='width'&&(v<240||v>360)))throw const FormatException('قيمة مظهر خارج الحدود');}
          else if(colors.contains(k)){if(v is! String||!colorPattern.hasMatch(v))throw const FormatException('لون غير صالح');}
          else if(flags.contains(k)){if(v is! bool)throw const FormatException('خيار مظهر غير صالح');}
          else if(k=='family'){if(!families.contains(v))throw const FormatException('خط غير مدعوم');}
          else if(k=='headerTitle'){if(v is! String||v.length>80)throw const FormatException('عنوان غير صالح');}
        }
      }
    }
    return clone(raw);
  }
  static Map<String,dynamic> component(Map profile,String scope,String name)=>clone((profile[scope] as Map?)?[name] as Map? ?? {});
  static void setComponent(Map profile,String scope,String name,Map values){
    final section=profile.putIfAbsent(scope,()=> <String,dynamic>{}) as Map;
    if(values.isEmpty){section.remove(name);if(section.isEmpty)profile.remove(scope);}else{section[name]=clone(values);}
  }
  static Color? color(Map m,String k){final v=m[k];return v is String&&colorPattern.hasMatch(v)?Color(0xff000000|int.parse(v.substring(1),radix:16)):null;}
  static double? number(Map m,String k)=>(m[k] as num?)?.toDouble();
  static Color? foreground(Map m){final bg=color(m,'background');return color(m,'foreground')??(bg==null?null:(ThemeData.estimateBrightnessForColor(bg)==Brightness.dark?Colors.white:Colors.black));}
  static RoundedRectangleBorder? shape(Map m){final r=number(m,'radius'),border=color(m,'border');if(r==null&&border==null)return null;return RoundedRectangleBorder(borderRadius:BorderRadius.circular(r??16),side:border==null?BorderSide.none:BorderSide(color:border));}
  static ThemeData theme(ThemeData base,Map profile,String scope){
    if((profile[scope] as Map?)?.isNotEmpty!=true)return base;
    final t=component(profile,scope,'typography');
    if(t.isNotEmpty){final f=t['family']=='system'?null:t['family'] as String?;final scale=(number(t,'font')??14)/14; base=base.copyWith(textTheme:base.textTheme.apply(fontFamily:f,fontSizeFactor:scale),primaryTextTheme:base.primaryTextTheme.apply(fontFamily:f,fontSizeFactor:scale));}
    final b=component(profile,scope,'button'),i=component(profile,scope,'input'),d=component(profile,scope,'dropdown'),p=component(profile,scope,'dialog'),a=component(profile,scope,'appBar'),n=component(profile,scope,'navigation'),w=component(profile,scope,'drawer');
    ButtonStyle buttons(ButtonStyle? original,{bool filled=false,bool elevated=false}){
      final bg=color(b,'background'),fg=filled?foreground(b):color(b,'foreground')??bg;
      return (original??const ButtonStyle()).merge(ButtonStyle(
        backgroundColor:filled&&bg!=null?WidgetStatePropertyAll(bg):null,
        foregroundColor:fg==null?null:WidgetStateProperty.resolveWith((states)=>states.contains(WidgetState.disabled)?null:fg),
        padding:number(b,'padding')==null?null:WidgetStatePropertyAll(EdgeInsets.all(number(b,'padding')!)),
        minimumSize:number(b,'height')==null?null:WidgetStatePropertyAll(Size(0,number(b,'height')!)),
        textStyle:number(b,'font')==null?null:WidgetStatePropertyAll(TextStyle(fontSize:number(b,'font'))),
        shape:shape(b)==null?null:WidgetStatePropertyAll(shape(b)!),
        side:color(b,'border')==null?null:WidgetStatePropertyAll(BorderSide(color:color(b,'border')!)),
        elevation:elevated&&number(b,'elevation')!=null?WidgetStatePropertyAll(number(b,'elevation')!):null,
      ));
    }
    OutlineInputBorder inputBorder(Map m,{bool focused=false})=>OutlineInputBorder(borderRadius:BorderRadius.circular(number(m,'radius')??14),borderSide:BorderSide(color:color(m,'border')??(focused?base.colorScheme.primary:base.colorScheme.outline),width:focused?2:1));
    InputDecorationThemeData inputTheme(Map m,InputDecorationThemeData original)=>original.copyWith(
      filled:color(m,'background')!=null?true:null,fillColor:color(m,'background'),
      labelStyle:TextStyle(color:foreground(m),fontSize:number(m,'font')),
      hintStyle:TextStyle(color:foreground(m),fontSize:number(m,'font')),
      contentPadding:number(m,'padding')!=null?EdgeInsets.all(number(m,'padding')!):number(m,'height')==null?null:EdgeInsets.symmetric(horizontal:14,vertical:(number(m,'height')!-22)/2),
      border:inputBorder(m),enabledBorder:inputBorder(m),focusedBorder:inputBorder(m,focused:true));
    TextStyle? text(Map m,TextStyle? original)=>foreground(m)==null&&number(m,'font')==null?original:(original??const TextStyle()).copyWith(color:foreground(m),fontSize:number(m,'font'));
    final navForeground=foreground(n),navIcon=number(n,'iconSize');
    return base.copyWith(
      filledButtonTheme:b.isEmpty?null:FilledButtonThemeData(style:buttons(base.filledButtonTheme.style,filled:true)),
      elevatedButtonTheme:b.isEmpty?null:ElevatedButtonThemeData(style:buttons(base.elevatedButtonTheme.style,filled:true,elevated:true)),
      outlinedButtonTheme:b.isEmpty?null:OutlinedButtonThemeData(style:buttons(base.outlinedButtonTheme.style)),
      textButtonTheme:b.isEmpty?null:TextButtonThemeData(style:buttons(base.textButtonTheme.style)),
      inputDecorationTheme:i.isEmpty?null:inputTheme(i,base.inputDecorationTheme),
      // Legacy DropdownButton menus use canvasColor; DropdownMenu uses MenuStyle.
      canvasColor:color(d,'background'),
      dropdownMenuTheme:d.isEmpty?null:DropdownMenuThemeData(textStyle:text(d,base.dropdownMenuTheme.textStyle),inputDecorationTheme:inputTheme(d,base.inputDecorationTheme),menuStyle:MenuStyle(backgroundColor:color(d,'background')==null?null:WidgetStatePropertyAll(color(d,'background')!),shape:shape(d)==null?null:WidgetStatePropertyAll(shape(d)!),elevation:number(d,'elevation')==null?null:WidgetStatePropertyAll(number(d,'elevation')!))),
      popupMenuTheme:d.isEmpty?null:base.popupMenuTheme.copyWith(color:color(d,'background'),shape:shape(d),elevation:number(d,'elevation'),textStyle:text(d,base.popupMenuTheme.textStyle)),
      dialogTheme:p.isEmpty?null:base.dialogTheme.copyWith(backgroundColor:color(p,'background'),shape:shape(p),elevation:number(p,'elevation'),titleTextStyle:text(p,base.dialogTheme.titleTextStyle??base.textTheme.titleLarge),contentTextStyle:text(p,base.dialogTheme.contentTextStyle??base.textTheme.bodyMedium)),
      appBarTheme:a.isEmpty?null:base.appBarTheme.copyWith(backgroundColor:color(a,'background'),foregroundColor:foreground(a),toolbarHeight:number(a,'height'),elevation:number(a,'elevation'),centerTitle:a['center'] as bool?,titleTextStyle:text(a,base.appBarTheme.titleTextStyle??base.textTheme.titleLarge),iconTheme:IconThemeData(color:foreground(a),size:number(a,'iconSize')),actionsIconTheme:IconThemeData(color:foreground(a),size:number(a,'iconSize'))),
      navigationBarTheme:n.isEmpty?null:base.navigationBarTheme.copyWith(backgroundColor:color(n,'background'),indicatorColor:color(n,'accent'),indicatorShape:shape(n),height:number(n,'height'),elevation:number(n,'elevation'),labelBehavior:n['labels']==null?null:n['labels']==true?NavigationDestinationLabelBehavior.alwaysShow:NavigationDestinationLabelBehavior.alwaysHide,labelTextStyle:WidgetStatePropertyAll(text(n,base.textTheme.labelMedium)),iconTheme:WidgetStateProperty.resolveWith((states)=>IconThemeData(color:states.contains(WidgetState.selected)?null:navForeground,size:navIcon))),
      bottomNavigationBarTheme:n.isEmpty?null:base.bottomNavigationBarTheme.copyWith(backgroundColor:color(n,'background'),selectedItemColor:color(n,'accent'),unselectedItemColor:navForeground,elevation:number(n,'elevation'),selectedLabelStyle:text(n,base.bottomNavigationBarTheme.selectedLabelStyle),unselectedLabelStyle:text(n,base.bottomNavigationBarTheme.unselectedLabelStyle),showSelectedLabels:n['labels'] as bool?,showUnselectedLabels:n['labels'] as bool?),
      drawerTheme:w.isEmpty?null:base.drawerTheme.copyWith(backgroundColor:color(w,'background'),width:number(w,'width'),elevation:number(w,'elevation'),shape:shape(w)),
    );
  }

}
);
  static const key = 'appearancePreview';
  static const components = <String,String>{
    'button':'الأزرار','input':'حقول الإدخال','dropdown':'القوائم المنسدلة',
    'dialog':'النوافذ المنبثقة','appBar':'الشريط العلوي',
    'navigation':'الشريط السفلي','drawer':'القائمة الجانبية','typography':'الخطوط العامة','card':'البطاقات',
  };
  static const scopes = {'home',...DesignContract.nativeTargets};
  static const fields = <String,Set<String>>{
    'button':{'background','foreground','radius','height','font','elevation','border','padding'},
    'input':{'background','foreground','radius','height','font','border','padding'},
    'dropdown':{'background','foreground','radius','height','font','border','elevation'},
    'dialog':{'background','foreground','radius','font','elevation','border'},
    'appBar':{'background','foreground','height','font','elevation','iconSize','center'},
    'navigation':{'background','foreground','accent','radius','height','font','elevation','iconSize','labels'},
    'drawer':{'background','foreground','accent','radius','width','font','elevation','iconSize','header','headerTitle','dense','padding','margin'},
    'typography':{'family','font'},
    'card':{'background','foreground','gradient','border','shadow','radius','height','width','font','iconSize','padding','margin','blur','offset','borderWidth','angle','family'},
  };
  static const ranges = <String,List<double>>{
    'radius':[0,36], 'height':[44,96], 'font':[12,24], 'elevation':[0,12],
    'iconSize':[16,48], 'width':[80,600], 'padding':[0,32], 'margin':[0,24], 'blur':[0,40], 'offset':[0,24], 'borderWidth':[0,6], 'angle':[0,360],
  };
  static const colors = {'background','foreground','accent','border','gradient','shadow'};
  static const families = {'system','sans-serif','serif','monospace'};
  static const flags = {'center','labels','header','dense'};
  static Map<String,dynamic> clone(Map value)=>Map<String,dynamic>.from(jsonDecode(jsonEncode(value)) as Map);
  static Map<String,dynamic> read(Object? raw){
    if(raw==null)return {};
    if(raw is! Map || raw.length>scopes.length)throw const FormatException('ملف مظهر غير صالح');
    for(final scope in raw.entries){
      if(!scopes.contains(scope.key)||scope.value is! Map)throw const FormatException('نطاق مظهر غير صالح');
      for(final component in (scope.value as Map).entries){
        final allowed=fields[component.key];
        if(allowed==null||component.value is! Map)throw const FormatException('عنصر مظهر غير صالح');
        for(final field in (component.value as Map).entries){
          final k=field.key,v=field.value;
          if(!allowed.contains(k))throw const FormatException('خاصية مظهر غير معروفة');
          final range=ranges[k];
          if(range!=null){if(v is! num||!v.isFinite||v<range.first||v>(component.key=='card'&&k=='height'?480:range.last)||(component.key=='drawer'&&k=='width'&&(v<240||v>360)))throw const FormatException('قيمة مظهر خارج الحدود');}
          else if(colors.contains(k)){if(v is! String||!colorPattern.hasMatch(v))throw const FormatException('لون غير صالح');}
          else if(flags.contains(k)){if(v is! bool)throw const FormatException('خيار مظهر غير صالح');}
          else if(k=='family'){if(!families.contains(v))throw const FormatException('خط غير مدعوم');}
          else if(k=='headerTitle'){if(v is! String||v.length>80)throw const FormatException('عنوان غير صالح');}
        }
      }
    }
    return clone(raw);
  }
  static Map<String,dynamic> component(Map profile,String scope,String name)=>clone((profile[scope] as Map?)?[name] as Map? ?? {});
  static void setComponent(Map profile,String scope,String name,Map values){
    final section=profile.putIfAbsent(scope,()=> <String,dynamic>{}) as Map;
    if(values.isEmpty){section.remove(name);if(section.isEmpty)profile.remove(scope);}else{section[name]=clone(values);}
  }
  static Color? color(Map m,String k){final v=m[k];return v is String&&colorPattern.hasMatch(v)?Color(0xff000000|int.parse(v.substring(1),radix:16)):null;}
  static double? number(Map m,String k)=>(m[k] as num?)?.toDouble();
  static Color? foreground(Map m){final bg=color(m,'background');return color(m,'foreground')??(bg==null?null:(ThemeData.estimateBrightnessForColor(bg)==Brightness.dark?Colors.white:Colors.black));}
  static RoundedRectangleBorder? shape(Map m){final r=number(m,'radius'),border=color(m,'border');if(r==null&&border==null)return null;return RoundedRectangleBorder(borderRadius:BorderRadius.circular(r??16),side:border==null?BorderSide.none:BorderSide(color:border));}
  static ThemeData theme(ThemeData base,Map profile,String scope){
    if((profile[scope] as Map?)?.isNotEmpty!=true)return base;
    final t=component(profile,scope,'typography');
    if(t.isNotEmpty){final f=t['family']=='system'?null:t['family'] as String?;final scale=(number(t,'font')??14)/14; base=base.copyWith(textTheme:base.textTheme.apply(fontFamily:f,fontSizeFactor:scale),primaryTextTheme:base.primaryTextTheme.apply(fontFamily:f,fontSizeFactor:scale));}
    final b=component(profile,scope,'button'),i=component(profile,scope,'input'),d=component(profile,scope,'dropdown'),p=component(profile,scope,'dialog'),a=component(profile,scope,'appBar'),n=component(profile,scope,'navigation'),w=component(profile,scope,'drawer');
    ButtonStyle buttons(ButtonStyle? original,{bool filled=false,bool elevated=false}){
      final bg=color(b,'background'),fg=filled?foreground(b):color(b,'foreground')??bg;
      return (original??const ButtonStyle()).merge(ButtonStyle(
        backgroundColor:filled&&bg!=null?WidgetStatePropertyAll(bg):null,
        foregroundColor:fg==null?null:WidgetStateProperty.resolveWith((states)=>states.contains(WidgetState.disabled)?null:fg),
        padding:number(b,'padding')==null?null:WidgetStatePropertyAll(EdgeInsets.all(number(b,'padding')!)),
        minimumSize:number(b,'height')==null?null:WidgetStatePropertyAll(Size(0,number(b,'height')!)),
        textStyle:number(b,'font')==null?null:WidgetStatePropertyAll(TextStyle(fontSize:number(b,'font'))),
        shape:shape(b)==null?null:WidgetStatePropertyAll(shape(b)!),
        side:color(b,'border')==null?null:WidgetStatePropertyAll(BorderSide(color:color(b,'border')!)),
        elevation:elevated&&number(b,'elevation')!=null?WidgetStatePropertyAll(number(b,'elevation')!):null,
      ));
    }
    OutlineInputBorder inputBorder(Map m,{bool focused=false})=>OutlineInputBorder(borderRadius:BorderRadius.circular(number(m,'radius')??14),borderSide:BorderSide(color:color(m,'border')??(focused?base.colorScheme.primary:base.colorScheme.outline),width:focused?2:1));
    InputDecorationThemeData inputTheme(Map m,InputDecorationThemeData original)=>original.copyWith(
      filled:color(m,'background')!=null?true:null,fillColor:color(m,'background'),
      labelStyle:TextStyle(color:foreground(m),fontSize:number(m,'font')),
      hintStyle:TextStyle(color:foreground(m),fontSize:number(m,'font')),
      contentPadding:number(m,'padding')!=null?EdgeInsets.all(number(m,'padding')!):number(m,'height')==null?null:EdgeInsets.symmetric(horizontal:14,vertical:(number(m,'height')!-22)/2),
      border:inputBorder(m),enabledBorder:inputBorder(m),focusedBorder:inputBorder(m,focused:true));
    TextStyle? text(Map m,TextStyle? original)=>foreground(m)==null&&number(m,'font')==null?original:(original??const TextStyle()).copyWith(color:foreground(m),fontSize:number(m,'font'));
    final navForeground=foreground(n),navIcon=number(n,'iconSize');
    return base.copyWith(
      filledButtonTheme:b.isEmpty?null:FilledButtonThemeData(style:buttons(base.filledButtonTheme.style,filled:true)),
      elevatedButtonTheme:b.isEmpty?null:ElevatedButtonThemeData(style:buttons(base.elevatedButtonTheme.style,filled:true,elevated:true)),
      outlinedButtonTheme:b.isEmpty?null:OutlinedButtonThemeData(style:buttons(base.outlinedButtonTheme.style)),
      textButtonTheme:b.isEmpty?null:TextButtonThemeData(style:buttons(base.textButtonTheme.style)),
      inputDecorationTheme:i.isEmpty?null:inputTheme(i,base.inputDecorationTheme),
      // Legacy DropdownButton menus use canvasColor; DropdownMenu uses MenuStyle.
      canvasColor:color(d,'background'),
      dropdownMenuTheme:d.isEmpty?null:DropdownMenuThemeData(textStyle:text(d,base.dropdownMenuTheme.textStyle),inputDecorationTheme:inputTheme(d,base.inputDecorationTheme),menuStyle:MenuStyle(backgroundColor:color(d,'background')==null?null:WidgetStatePropertyAll(color(d,'background')!),shape:shape(d)==null?null:WidgetStatePropertyAll(shape(d)!),elevation:number(d,'elevation')==null?null:WidgetStatePropertyAll(number(d,'elevation')!))),
      popupMenuTheme:d.isEmpty?null:base.popupMenuTheme.copyWith(color:color(d,'background'),shape:shape(d),elevation:number(d,'elevation'),textStyle:text(d,base.popupMenuTheme.textStyle)),
      dialogTheme:p.isEmpty?null:base.dialogTheme.copyWith(backgroundColor:color(p,'background'),shape:shape(p),elevation:number(p,'elevation'),titleTextStyle:text(p,base.dialogTheme.titleTextStyle??base.textTheme.titleLarge),contentTextStyle:text(p,base.dialogTheme.contentTextStyle??base.textTheme.bodyMedium)),
      appBarTheme:a.isEmpty?null:base.appBarTheme.copyWith(backgroundColor:color(a,'background'),foregroundColor:foreground(a),toolbarHeight:number(a,'height'),elevation:number(a,'elevation'),centerTitle:a['center'] as bool?,titleTextStyle:text(a,base.appBarTheme.titleTextStyle??base.textTheme.titleLarge),iconTheme:IconThemeData(color:foreground(a),size:number(a,'iconSize')),actionsIconTheme:IconThemeData(color:foreground(a),size:number(a,'iconSize'))),
      navigationBarTheme:n.isEmpty?null:base.navigationBarTheme.copyWith(backgroundColor:color(n,'background'),indicatorColor:color(n,'accent'),indicatorShape:shape(n),height:number(n,'height'),elevation:number(n,'elevation'),labelBehavior:n['labels']==null?null:n['labels']==true?NavigationDestinationLabelBehavior.alwaysShow:NavigationDestinationLabelBehavior.alwaysHide,labelTextStyle:WidgetStatePropertyAll(text(n,base.textTheme.labelMedium)),iconTheme:WidgetStateProperty.resolveWith((states)=>IconThemeData(color:states.contains(WidgetState.selected)?null:navForeground,size:navIcon))),
      bottomNavigationBarTheme:n.isEmpty?null:base.bottomNavigationBarTheme.copyWith(backgroundColor:color(n,'background'),selectedItemColor:color(n,'accent'),unselectedItemColor:navForeground,elevation:number(n,'elevation'),selectedLabelStyle:text(n,base.bottomNavigationBarTheme.selectedLabelStyle),unselectedLabelStyle:text(n,base.bottomNavigationBarTheme.unselectedLabelStyle),showSelectedLabels:n['labels'] as bool?,showUnselectedLabels:n['labels'] as bool?),
      drawerTheme:w.isEmpty?null:base.drawerTheme.copyWith(backgroundColor:color(w,'background'),width:number(w,'width'),elevation:number(w,'elevation'),shape:shape(w)),
    );
  }

}
