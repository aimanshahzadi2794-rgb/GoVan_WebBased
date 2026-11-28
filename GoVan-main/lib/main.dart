import 'package:flutter/material.dart';
import 'features/shared/design_system.dart';
import 'features/shared/models.dart';
import 'features/shared/role_entry_screen.dart';
import 'features/shared/role_home_screen.dart';
import 'features/shared/api_auth.dart';

void main() => runApp(const GoVanApp());

class GoVanApp extends StatelessWidget {
  const GoVanApp({super.key});
  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'GoVan',
    debugShowCheckedModeBanner: false,
    theme: goVanTheme(),
    home: const _StartupGate(),
    routes: {
      '/welcome': (_) => const RoleEntryScreen(),
      '/student': (_) => const RoleHomeScreen(role: UserRole.student),
      '/guardian': (_) => const RoleHomeScreen(role: UserRole.guardian),
      '/driver': (_) => const RoleHomeScreen(role: UserRole.driver),
    },
  );
}

class _StartupGate extends StatefulWidget { const _StartupGate(); @override State<_StartupGate> createState()=>_StartupGateState(); }
class _StartupGateState extends State<_StartupGate> {
 bool checking=true; String? error;
 @override void initState(){super.initState(); _restore();}
 Future<void> _restore() async { try { final u=await authService.restore(); if(!mounted)return; if(u!=null){ final d=destinationForRole(u.role)!; Navigator.pushReplacementNamed(context, switch(d){MobileDestination.student=>'/student',MobileDestination.guardian=>'/guardian',MobileDestination.driver=>'/driver'}); return; } } on ApiFailure catch(e){error=e.message;} if(mounted)setState(()=>checking=false); }
 @override Widget build(BuildContext context)=>checking
   ? Scaffold(body: Container(decoration: const BoxDecoration(gradient: LinearGradient(begin: Alignment.topLeft,end: Alignment.bottomRight,colors:[Color(0xFF102A43),Color(0xFF0D9488)])),child: const Center(child: Column(mainAxisSize: MainAxisSize.min,children:[Icon(Icons.route_rounded,size:72,color:Colors.white),SizedBox(height:18),Text('GoVan',style:TextStyle(color:Colors.white,fontSize:32,fontWeight:FontWeight.bold)),SizedBox(height:8),Text('Smarter Journeys. Safer Rides.',style:TextStyle(color:Colors.white70)),SizedBox(height:24),CircularProgressIndicator(color:Colors.white)])))
   : RoleEntryScreen(startupError:error);
}
