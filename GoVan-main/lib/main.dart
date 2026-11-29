import 'package:flutter/material.dart';
import 'package:flutter_animate/flutter_animate.dart';
import 'app/theme/govan_theme.dart';
import 'app/theme/govan_colors.dart';
import 'app/widgets/animated_gradient_bg.dart';
import 'app/widgets/govan_logo.dart';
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

class _StartupGate extends StatefulWidget {
  const _StartupGate();
  @override
  State<_StartupGate> createState() => _StartupGateState();
}

class _StartupGateState extends State<_StartupGate> {
  bool _checking = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _restore();
  }

  Future<void> _restore() async {
    final minDelay = Future<void>.delayed(const Duration(milliseconds: 1650));
    MobileUser? restoredUser;
    try {
      restoredUser = await authService.restore();
    } on ApiFailure catch (e) {
      _error = e.message;
    }

    await minDelay;
    if (!mounted) return;

    if (restoredUser != null) {
      final d = destinationForRole(restoredUser.role);
      if (d != null) {
        _navigateToRole(d);
        return;
      }
    }

    setState(() => _checking = false);
  }

  void _navigateToRole(MobileDestination d) {
    final target = switch (d) {
      MobileDestination.student => const RoleHomeScreen(role: UserRole.student),
      MobileDestination.guardian => const RoleHomeScreen(
        role: UserRole.guardian,
      ),
      MobileDestination.driver => const RoleHomeScreen(role: UserRole.driver),
    };

    Navigator.pushReplacement(
      context,
      PageRouteBuilder<void>(
        pageBuilder: (_, __, ___) => target,
        transitionDuration: const Duration(milliseconds: 420),
        transitionsBuilder: (_, anim, __, child) => FadeTransition(
          opacity: CurvedAnimation(parent: anim, curve: Curves.easeOut),
          child: child,
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedSwitcher(
      duration: const Duration(milliseconds: 450),
      switchInCurve: Curves.easeOutCubic,
      switchOutCurve: Curves.easeIn,
      transitionBuilder: (child, anim) =>
          FadeTransition(opacity: anim, child: child),
      child: _checking
          ? const _SplashView(key: ValueKey('splash'))
          : RoleEntryScreen(key: const ValueKey('entry'), startupError: _error),
    );
  }
}

/// Branded splash screen with animated gradient, logo slot, and tagline.
class _SplashView extends StatelessWidget {
  const _SplashView({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: AnimatedGradientBg(
        child: Stack(
          children: [
            // Subtle background route-glow accents
            Positioned(
              top: -80,
              right: -60,
              child: Container(
                width: 240,
                height: 240,
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  color: GoVanColors.sky.withValues(alpha: .10),
                ),
              ),
            ),
            Positioned(
              bottom: -100,
              left: -70,
              child: Container(
                width: 280,
                height: 280,
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  color: GoVanColors.teal.withValues(alpha: .16),
                ),
              ),
            ),
            SafeArea(
              child: Center(
                child: Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 28),
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      const GoVanLogo(
                            size: GoVanLogoSize.large,
                            brightness: Brightness.light,
                          )
                          .animate()
                          .fadeIn(duration: 700.ms, curve: Curves.easeOut)
                          .scale(
                            begin: const Offset(0.84, 0.84),
                            end: const Offset(1.0, 1.0),
                            duration: 700.ms,
                            curve: Curves.easeOutBack,
                          ),
                      const SizedBox(height: 20),
                      Text(
                            'Smarter Journeys. Safer Rides.',
                            textAlign: TextAlign.center,
                            style: TextStyle(
                              color: GoVanColors.white.withValues(alpha: .84),
                              fontSize: 15,
                              fontWeight: FontWeight.w500,
                              letterSpacing: 0.4,
                            ),
                          )
                          .animate(delay: 350.ms)
                          .fadeIn(duration: 550.ms)
                          .slideY(begin: 0.25, end: 0, duration: 550.ms),
                      const SizedBox(height: 44),
                      SizedBox(
                        width: 26,
                        height: 26,
                        child: CircularProgressIndicator(
                          strokeWidth: 2.5,
                          color: GoVanColors.white.withValues(alpha: .70),
                        ),
                      ).animate(delay: 650.ms).fadeIn(duration: 400.ms),
                    ],
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
