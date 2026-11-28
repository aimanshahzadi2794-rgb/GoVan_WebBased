import 'package:flutter/material.dart';

class GoVanColors {
  static const ink = Color(0xFF14263D);
  static const muted = Color(0xFF6E7C8F);
  static const canvas = Color(0xFFF4F7FB);
  static const navy = Color(0xFF17385B);
  static const teal = Color(0xFF1DAA96);
  static const blue = Color(0xFF4A83F6);
  static const amber = Color(0xFFF2A93B);
  static const red = Color(0xFFDA5C61);
  static const line = Color(0xFFE4EAF1);
}

ThemeData goVanTheme() => ThemeData(
  useMaterial3: true,
  scaffoldBackgroundColor: GoVanColors.canvas,
  colorScheme: ColorScheme.fromSeed(
    seedColor: GoVanColors.navy,
    primary: GoVanColors.navy,
    secondary: GoVanColors.teal,
    surface: Colors.white,
  ),
  appBarTheme: const AppBarTheme(
    backgroundColor: GoVanColors.canvas,
    foregroundColor: GoVanColors.ink,
    elevation: 0,
    centerTitle: false,
  ),
  inputDecorationTheme: InputDecorationTheme(
    filled: true,
    fillColor: Colors.white,
    hintStyle: const TextStyle(color: GoVanColors.muted),
    contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 15),
    border: OutlineInputBorder(
      borderRadius: BorderRadius.circular(14),
      borderSide: const BorderSide(color: GoVanColors.line),
    ),
    enabledBorder: OutlineInputBorder(
      borderRadius: BorderRadius.circular(14),
      borderSide: const BorderSide(color: GoVanColors.line),
    ),
    focusedBorder: OutlineInputBorder(
      borderRadius: BorderRadius.circular(14),
      borderSide: const BorderSide(color: GoVanColors.teal, width: 1.5),
    ),
  ),
  textTheme: const TextTheme(
    headlineSmall: TextStyle(
      fontSize: 25,
      height: 1.2,
      fontWeight: FontWeight.w800,
      color: GoVanColors.ink,
    ),
    titleLarge: TextStyle(
      fontSize: 19,
      fontWeight: FontWeight.w700,
      color: GoVanColors.ink,
    ),
    titleMedium: TextStyle(
      fontSize: 15,
      fontWeight: FontWeight.w700,
      color: GoVanColors.ink,
    ),
    bodyMedium: TextStyle(fontSize: 14, height: 1.45, color: GoVanColors.ink),
    bodySmall: TextStyle(fontSize: 12, height: 1.4, color: GoVanColors.muted),
  ),
  cardTheme: CardThemeData(
    color: Colors.white,
    elevation: 0,
    margin: EdgeInsets.zero,
    shape: RoundedRectangleBorder(
      borderRadius: BorderRadius.circular(20),
      side: const BorderSide(color: GoVanColors.line),
    ),
  ),
  navigationBarTheme: const NavigationBarThemeData(
    backgroundColor: Colors.white,
    indicatorColor: Color(0xFFE4F4F1),
    labelTextStyle: WidgetStatePropertyAll(
      TextStyle(fontSize: 11, fontWeight: FontWeight.w600),
    ),
  ),
);

class DemoBanner extends StatelessWidget {
  const DemoBanner({super.key});
  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 9),
    decoration: BoxDecoration(
      color: const Color(0xFFEAF1FF),
      borderRadius: BorderRadius.circular(12),
    ),
    child: const Row(
      children: [
        Icon(Icons.science_outlined, size: 16, color: GoVanColors.blue),
        SizedBox(width: 8),
        Expanded(
          child: Text(
            'DEMO DATA · Not live vehicle or service information',
            style: TextStyle(
              fontSize: 11,
              color: GoVanColors.navy,
              fontWeight: FontWeight.w600,
            ),
          ),
        ),
      ],
    ),
  );
}

class SurfaceCard extends StatelessWidget {
  const SurfaceCard({
    super.key,
    required this.child,
    this.padding = const EdgeInsets.all(16),
  });
  final Widget child;
  final EdgeInsets padding;
  @override
  Widget build(BuildContext context) => Card(
    child: Padding(padding: padding, child: child),
  );
}

class StatusTag extends StatelessWidget {
  const StatusTag(this.label, {super.key, this.tone = GoVanColors.teal});
  final String label;
  final Color tone;
  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
    decoration: BoxDecoration(
      color: tone.withValues(alpha: .11),
      borderRadius: BorderRadius.circular(50),
    ),
    child: Text(
      label,
      style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700, color: tone),
    ),
  );
}

class SectionTitle extends StatelessWidget {
  const SectionTitle(this.title, {super.key, this.trailing});
  final String title;
  final Widget? trailing;
  @override
  Widget build(BuildContext context) => Row(
    children: [
      Expanded(
        child: Text(title, style: Theme.of(context).textTheme.titleLarge),
      ),
      if (trailing != null) trailing!,
    ],
  );
}

void showDemoMessage(BuildContext context, String message) =>
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(message),
        behavior: SnackBarBehavior.floating,
        duration: const Duration(seconds: 2),
      ),
    );
