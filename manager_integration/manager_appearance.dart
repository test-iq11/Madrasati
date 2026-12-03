import 'package:flutter/material.dart';

/// Data-only Material appearance reader. Reject unsupported properties rather
/// than claiming they are applied.
class ManagerAppearance {
  static const scopes={'home','schedule','records','notifications','library','lists','questions','khattati','schoolTools'};
  static const supported=<String,Set<String>>{
    'button':{'background','foreground','radius','height','font','elevation','border','padding'},
    'input':{'background','foreground','radius','font','border','padding'},
    'dropdown':{'background','foreground','radius','font','elevation'},
    'dialog':{'background','foreground','radius','font','elevation','border'},
    'appBar':{'background','foreground','height','font','elevation','iconSize','center'},
    'navigation':{'background','foreground','accent','height','font','elevation','iconSize','labels'},
    'drawer':{'background','radius','width','elevation'},
    'typography':{'font','family'},
    'card':{'background','border','radius','shadow','margin'},
  };
  static const ranges=<String,List<num>>{'radius':[0,36],'height':[44,96],'font':[12,24],'elevation':[0,12],'iconSize':[16,48],'width':[240,360],'padding':[0,32],'margin':[0,24]};
  static const colors={'background','foreground','accent','border','shadow'};
  static final colorPattern=RegExp(r'^#[0-9a-fA-F]{6}$');
  static Map<String,dynamic> read(Object? raw) {
    if(raw==null)return {};
    if(raw is! Map||raw.length>scopes.length)throw const FormatException('ملف المظهر غير صالح');
    final result=<String,dynamic>{};
    for(final s in raw.entries){
      if(!scopes.contains(s.key)||s.value is! Map)throw const FormatException('قسم مظهر غير صالح');
      final components=<String,dynamic>{};
      for(final c in (s.value as Map).entries){
        if(c.value is! Map||!supported.containsKey(c.key))throw FormatException('عنصر مظهر غير مدعوم: '+c.key.toString());
        final values=<String,dynamic>{};
        for(final e in (c.value as Map).entries){
          if(!supported[c.key]!.contains(e.key))throw FormatException('خاصية غير مدعومة: '+s.key.toString()+'/'+c.key.toString()+'/'+e.key.toString());
          final k=e.key,v=e.value,range=ranges[e.key];
          if(range!=null){
            if(v is! num||!v.isFinite||v<range.first||v>range.last)throw FormatException('قيمة خارج الحدود: $k');
          }else if(colors.contains(k)){
            if(v is! String||!colorPattern.hasMatch(v))throw const FormatException('لون غير صالح');
          }else if(k=='family'){
            if(!{'system','sans-serif','serif','monospace'}.contains(v))throw const FormatException('خط غير مدعوم');
          }else if(v is! bool){throw const FormatException('قيمة منطقية غير صالحة');}
          values[k as String]=v;
        }
        components[c.key as String]=values;
      }
      result[s.key as String]=components;
    }
    return result;
  }
  static ThemeData apply(ThemeData base,Map profile,String scope){
    final section=profile[scope];
    if(section is! Map||section.isEmpty)return base;
    Map part(String key)=>section[key] as Map? ?? const {};
    Color? color(Map m,String k){final v=m[k];return v is String&&colorPattern.hasMatch(v)?Color(0xff000000|int.parse(v.substring(1),radix:16)):null;}
    double? number(Map m,String k)=>(m[k] as num?)?.toDouble();
    Color? foreground(Map m){final bg=color(m,'background');return color(m,'foreground')??(bg==null?null:ThemeData.estimateBrightnessForColor(bg)==Brightness.dark?Colors.white:Colors.black);}
    RoundedRectangleBorder? shape(Map m){final r=number(m,'radius'),b=color(m,'border');return r==null&&b==null?null:RoundedRectangleBorder(borderRadius:BorderRadius.circular(r??16),side:b==null?BorderSide.none:BorderSide(color:b));}
    TextStyle? text(Map m,TextStyle? old)=>foreground(m)==null&&number(m,'font')==null?old:(old??const TextStyle()).copyWith(color:foreground(m),fontSize:number(m,'font'));
    final t=part('typography');
    if(t.isNotEmpty){final family=t['family']=='system'?null:t['family'] as String?;final scale=(number(t,'font')??14)/14;base=base.copyWith(textTheme:base.textTheme.apply(fontFamily:family,fontSizeFactor:scale),primaryTextTheme:base.primaryTextTheme.apply(fontFamily:family,fontSizeFactor:scale));}
    final b=part('button'),i=part('input'),d=part('dropdown'),p=part('dialog'),a=part('appBar'),n=part('navigation'),w=part('drawer'),c=part('card');
    ButtonStyle buttons(ButtonStyle? old,bool filled){
      final bg=color(b,'background'),fg=filled?foreground(b):color(b,'foreground')??bg;
      return (old??const ButtonStyle()).merge(ButtonStyle(
        backgroundColor:filled&&bg!=null?WidgetStateProperty.resolveWith((states)=>states.contains(WidgetState.disabled)?null:bg):null,
        foregroundColor:fg==null?null:WidgetStateProperty.resolveWith((states)=>states.contains(WidgetState.disabled)?null:fg),
        shape:shape(b)==null?null:WidgetStatePropertyAll(shape(b)!),
        side:color(b,'border')==null?null:WidgetStatePropertyAll(BorderSide(color:color(b,'border')!)),
        minimumSize:number(b,'height')==null?null:WidgetStatePropertyAll(Size(0,number(b,'height')!)),
        padding:number(b,'padding')==null?null:WidgetStatePropertyAll(EdgeInsets.all(number(b,'padding')!)),
        textStyle:number(b,'font')==null?null:WidgetStatePropertyAll(TextStyle(fontSize:number(b,'font'))),
        elevation:number(b,'elevation')==null?null:WidgetStatePropertyAll(number(b,'elevation')!),
      ));
    }
    OutlineInputBorder? inputBorder(Map m)=>number(m,'radius')==null&&color(m,'border')==null?null:OutlineInputBorder(borderRadius:BorderRadius.circular(number(m,'radius')??14),borderSide:BorderSide(color:color(m,'border')??base.colorScheme.outline));
    final ni=number(n,'iconSize'),nf=foreground(n);
    return base.copyWith(
      filledButtonTheme:b.isEmpty?null:FilledButtonThemeData(style:buttons(base.filledButtonTheme.style,true)),
      elevatedButtonTheme:b.isEmpty?null:ElevatedButtonThemeData(style:buttons(base.elevatedButtonTheme.style,true)),
      outlinedButtonTheme:b.isEmpty?null:OutlinedButtonThemeData(style:buttons(base.outlinedButtonTheme.style,false)),
      textButtonTheme:b.isEmpty?null:TextButtonThemeData(style:buttons(base.textButtonTheme.style,false)),
      inputDecorationTheme:i.isEmpty?null:base.inputDecorationTheme.copyWith(
        filled:color(i,'background')!=null?true:null,fillColor:color(i,'background'),
        labelStyle:text(i,base.inputDecorationTheme.labelStyle),hintStyle:text(i,base.inputDecorationTheme.hintStyle),
        border:inputBorder(i),enabledBorder:inputBorder(i),focusedBorder:inputBorder(i),
        contentPadding:number(i,'padding')==null?null:EdgeInsets.all(number(i,'padding')!)),
      canvasColor:color(d,'background'),
      dropdownMenuTheme:d.isEmpty?null:base.dropdownMenuTheme.copyWith(textStyle:text(d,base.dropdownMenuTheme.textStyle),menuStyle:MenuStyle(backgroundColor:color(d,'background')==null?null:WidgetStatePropertyAll(color(d,'background')!),shape:shape(d)==null?null:WidgetStatePropertyAll(shape(d)!),elevation:number(d,'elevation')==null?null:WidgetStatePropertyAll(number(d,'elevation')!))),
      popupMenuTheme:d.isEmpty?null:base.popupMenuTheme.copyWith(color:color(d,'background'),shape:shape(d),elevation:number(d,'elevation'),textStyle:text(d,base.popupMenuTheme.textStyle)),
      dialogTheme:p.isEmpty?null:base.dialogTheme.copyWith(backgroundColor:color(p,'background'),shape:shape(p),elevation:number(p,'elevation'),titleTextStyle:text(p,base.dialogTheme.titleTextStyle??base.textTheme.titleLarge),contentTextStyle:text(p,base.dialogTheme.contentTextStyle??base.textTheme.bodyMedium)),
      appBarTheme:a.isEmpty?null:base.appBarTheme.copyWith(backgroundColor:color(a,'background'),foregroundColor:foreground(a),toolbarHeight:number(a,'height'),elevation:number(a,'elevation'),centerTitle:a['center'] as bool?,titleTextStyle:text(a,base.appBarTheme.titleTextStyle??base.textTheme.titleLarge),iconTheme:IconThemeData(color:foreground(a),size:number(a,'iconSize'))),
      navigationBarTheme:n.isEmpty?null:base.navigationBarTheme.copyWith(backgroundColor:color(n,'background'),indicatorColor:color(n,'accent'),height:number(n,'height'),elevation:number(n,'elevation'),labelBehavior:n['labels']==null?null:n['labels']==true?NavigationDestinationLabelBehavior.alwaysShow:NavigationDestinationLabelBehavior.alwaysHide,labelTextStyle:WidgetStatePropertyAll(text(n,base.textTheme.labelMedium)),iconTheme:WidgetStateProperty.resolveWith((states)=>IconThemeData(color:states.contains(WidgetState.selected)?null:nf,size:ni))),
      bottomNavigationBarTheme:n.isEmpty?null:base.bottomNavigationBarTheme.copyWith(backgroundColor:color(n,'background'),selectedItemColor:color(n,'accent'),unselectedItemColor:nf,elevation:number(n,'elevation'),selectedLabelStyle:text(n,base.bottomNavigationBarTheme.selectedLabelStyle),unselectedLabelStyle:text(n,base.bottomNavigationBarTheme.unselectedLabelStyle),showSelectedLabels:n['labels'] as bool?,showUnselectedLabels:n['labels'] as bool?),
      drawerTheme:w.isEmpty?null:base.drawerTheme.copyWith(backgroundColor:color(w,'background'),width:number(w,'width'),elevation:number(w,'elevation'),shape:shape(w)),
      cardTheme:c.isEmpty?null:base.cardTheme.copyWith(color:color(c,'background'),shape:shape(c),shadowColor:color(c,'shadow'),margin:number(c,'margin')==null?null:EdgeInsets.all(number(c,'margin')!)),
    );
  }
}
