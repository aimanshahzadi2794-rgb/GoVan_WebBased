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
    this.leadContent,
  });

  final String title;
  final String subtitle;
  final Widget child;
  final VoidCallback? onBack;
  final Widget? topBanner;
  final Widget? footer;
  final Widget? leadContent;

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
                padding: const EdgeInsets.fromLTRB(20, 14, 20, 28),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Row(
                      children: [
                        if (onBack != null) ...[
                          _BackButton(onBack!),
                          const SizedBox(width: 12),
                        ],
                        const GoVanLogo(size: GoVanLogoSize.small),
                        const SizedBox(width: 10),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                'GoVan',
                                style: AuthText.title.copyWith(fontSize: 20),
                              ),
                              Text('School transport', style: AuthText.caption),
                            ],
                          ),
                        ),
                      ],
                    ),
                    if (topBanner != null) ...[
                      topBanner!,
                      const SizedBox(height: 12),
                    ],
                    const SizedBox(height: 20),
                    if (leadContent != null) ...[
                      leadContent!,
                      const SizedBox(height: 24),
                    ],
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
                    const SizedBox(height: 18),
                    Container(
                      padding: const EdgeInsets.all(20),
                      decoration: BoxDecoration(
                        color: Colors.white,
                        borderRadius: BorderRadius.circular(24),
                        border: Border.all(color: AuthColors.fieldBorder),
                        boxShadow: const [
                          BoxShadow(
                            color: Color(0x120077B5),
                            blurRadius: 24,
                            offset: Offset(0, 8),
                          ),
                        ],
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
