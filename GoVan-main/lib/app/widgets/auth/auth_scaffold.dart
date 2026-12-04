import 'package:flutter/material.dart';
import '../../theme/auth_theme.dart';
import '../govan_logo.dart';

/// Shared layout for every auth screen: soft gradient, back button, logo,
/// centered title/subtitle, then the screen body.
class AuthScaffold extends StatelessWidget {
  const AuthScaffold({
    super.key,
    required this.title,
    required this.subtitle,
    required this.child,
    this.onBack,
    this.topBanner,
    this.footer,
  });

  final String title;
  final String subtitle;
  final Widget child;
  final VoidCallback? onBack;
  final Widget? topBanner;
  final Widget? footer;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AuthColors.bgTop,
      body: Container(
        width: double.infinity,
        height: double.infinity,
        decoration: const BoxDecoration(gradient: AuthColors.background),
        child: SafeArea(
          child: Align(
            alignment: Alignment.topCenter,
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 480),
              child: SingleChildScrollView(
                keyboardDismissBehavior:
                    ScrollViewKeyboardDismissBehavior.onDrag,
                padding: const EdgeInsets.fromLTRB(24, 8, 24, 24),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    SizedBox(
                      height: 48,
                      child: Align(
                        alignment: Alignment.centerLeft,
                        child: onBack == null
                            ? const Text(
                                'GOVAN  /  SCHOOL TRANSPORT',
                                style: TextStyle(
                                  fontSize: 11,
                                  fontWeight: FontWeight.w700,
                                  letterSpacing: 1.2,
                                  color: AuthColors.primary,
                                ),
                              )
                            : _BackButton(onBack!),
                      ),
                    ),
                    if (topBanner != null) ...[
                      topBanner!,
                      const SizedBox(height: 12),
                    ],
                    const Align(
                      alignment: Alignment.centerLeft,
                      child: GoVanLogo(
                        size: GoVanLogoSize.medium,
                        brightness: Brightness.dark,
                      ),
                    ),
                    const SizedBox(height: 18),
                    Text(
                      title,
                      textAlign: TextAlign.start,
                      style: AuthText.title,
                    ),
                    const SizedBox(height: 8),
                    Padding(
                      padding: EdgeInsets.zero,
                      child: Text(
                        subtitle,
                        textAlign: TextAlign.start,
                        style: AuthText.subtitle,
                      ),
                    ),
                    const SizedBox(height: 28),
                    Container(
                      padding: const EdgeInsets.all(20),
                      decoration: BoxDecoration(
                        color: Colors.white,
                        borderRadius: BorderRadius.circular(24),
                        border: Border.all(color: AuthColors.fieldBorder),
                      ),
                      child: child,
                    ),
                    if (footer != null) ...[
                      const SizedBox(height: 24),
                      footer!,
                    ],
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _BackButton extends StatelessWidget {
  const _BackButton(this.onTap);
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => Material(
    color: Colors.white.withValues(alpha: .85),
    shape: const CircleBorder(),
    child: InkWell(
      customBorder: const CircleBorder(),
      onTap: onTap,
      child: const SizedBox(
        width: 48,
        height: 48,
        child: Icon(
          Icons.arrow_back_rounded,
          size: 20,
          color: AuthColors.heading,
        ),
      ),
    ),
  );
}
