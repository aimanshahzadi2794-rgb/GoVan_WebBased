import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'govan_colors.dart';

/// Premium GoVan Material 3 theme.
///
/// Call `goVanTheme()` once in your `MaterialApp.theme`.
ThemeData goVanTheme() {
  final base = GoogleFonts.interTextTheme();

  return ThemeData(
    useMaterial3: true,
    brightness: Brightness.light,
    scaffoldBackgroundColor: GoVanColors.canvas,

    // ── Color scheme ──────────────────────────────────────────
    colorScheme: ColorScheme.fromSeed(
      seedColor: GoVanColors.brandBlue,
      primary: GoVanColors.brandPrimary,
      secondary: GoVanColors.brandTeal,
      tertiary: GoVanColors.sky,
      surface: GoVanColors.white,
      error: GoVanColors.error,
    ),

    // ── App bar ───────────────────────────────────────────────
    appBarTheme: AppBarTheme(
      backgroundColor: GoVanColors.canvas,
      foregroundColor: GoVanColors.ink,
      elevation: 0,
      scrolledUnderElevation: 0.5,
      centerTitle: false,
      titleTextStyle: base.titleLarge?.copyWith(
        fontWeight: FontWeight.w800,
        color: GoVanColors.ink,
        fontSize: 19,
      ),
    ),

    // ── Input decoration ──────────────────────────────────────
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: GoVanColors.white,
      hintStyle: const TextStyle(color: GoVanColors.muted, fontSize: 14),
      labelStyle: const TextStyle(color: GoVanColors.muted, fontSize: 14),
      contentPadding: const EdgeInsets.symmetric(horizontal: 18, vertical: 16),
      border: OutlineInputBorder(
        borderRadius: BorderRadius.circular(16),
        borderSide: const BorderSide(color: GoVanColors.line),
      ),
      enabledBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(16),
        borderSide: const BorderSide(color: GoVanColors.line),
      ),
      focusedBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(16),
        borderSide: const BorderSide(color: GoVanColors.brandPrimary, width: 1.6),
      ),
      errorBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(16),
        borderSide: const BorderSide(color: GoVanColors.error, width: 1.2),
      ),
      focusedErrorBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(16),
        borderSide: const BorderSide(color: GoVanColors.error, width: 1.6),
      ),
    ),

    // ── Typography ────────────────────────────────────────────
    textTheme: base.copyWith(
      headlineLarge: base.headlineLarge?.copyWith(
        fontSize: 30,
        height: 1.15,
        fontWeight: FontWeight.w900,
        color: GoVanColors.ink,
        letterSpacing: -0.5,
      ),
      headlineSmall: base.headlineSmall?.copyWith(
        fontSize: 25,
        height: 1.2,
        fontWeight: FontWeight.w800,
        color: GoVanColors.ink,
      ),
      titleLarge: base.titleLarge?.copyWith(
        fontSize: 19,
        fontWeight: FontWeight.w700,
        color: GoVanColors.ink,
      ),
      titleMedium: base.titleMedium?.copyWith(
        fontSize: 15,
        fontWeight: FontWeight.w700,
        color: GoVanColors.ink,
      ),
      bodyLarge: base.bodyLarge?.copyWith(
        fontSize: 15,
        height: 1.5,
        color: GoVanColors.ink,
      ),
      bodyMedium: base.bodyMedium?.copyWith(
        fontSize: 14,
        height: 1.45,
        color: GoVanColors.ink,
      ),
      bodySmall: base.bodySmall?.copyWith(
        fontSize: 12,
        height: 1.4,
        color: GoVanColors.muted,
      ),
      labelLarge: base.labelLarge?.copyWith(
        fontWeight: FontWeight.w700,
        letterSpacing: 0.3,
      ),
    ),

    // ── Cards ─────────────────────────────────────────────────
    cardTheme: CardThemeData(
      color: GoVanColors.white,
      elevation: 0,
      margin: EdgeInsets.zero,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(20),
        side: const BorderSide(color: GoVanColors.line),
      ),
    ),

    // ── Buttons ───────────────────────────────────────────────
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(
        backgroundColor: GoVanColors.navy,
        foregroundColor: GoVanColors.white,
        padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 16),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
        textStyle: const TextStyle(
          fontSize: 15,
          fontWeight: FontWeight.w700,
          letterSpacing: 0.2,
        ),
      ),
    ),

    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        foregroundColor: GoVanColors.navy,
        padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 16),
        side: const BorderSide(color: GoVanColors.navy, width: 1.4),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
        textStyle: const TextStyle(
          fontSize: 15,
          fontWeight: FontWeight.w700,
          letterSpacing: 0.2,
        ),
      ),
    ),

    textButtonTheme: TextButtonThemeData(
      style: TextButton.styleFrom(
        foregroundColor: GoVanColors.teal,
        textStyle: const TextStyle(fontWeight: FontWeight.w700),
      ),
    ),

    // ── Bottom nav ────────────────────────────────────────────
    navigationBarTheme: NavigationBarThemeData(
      backgroundColor: GoVanColors.white,
      elevation: 2,
      surfaceTintColor: Colors.transparent,
      indicatorColor: GoVanColors.tealSurface,
      labelTextStyle: WidgetStatePropertyAll(
        base.labelSmall?.copyWith(fontSize: 11, fontWeight: FontWeight.w600),
      ),
    ),

    // ── Chips ─────────────────────────────────────────────────
    chipTheme: ChipThemeData(
      backgroundColor: GoVanColors.canvas,
      selectedColor: GoVanColors.tealSurface,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(50)),
    ),

    // ── Dividers ──────────────────────────────────────────────
    dividerTheme: const DividerThemeData(color: GoVanColors.line, thickness: 1),

    // ── Bottom sheets ─────────────────────────────────────────
    bottomSheetTheme: const BottomSheetThemeData(
      backgroundColor: GoVanColors.white,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
      ),
    ),

    // ── Snackbar ──────────────────────────────────────────────
    snackBarTheme: SnackBarThemeData(
      behavior: SnackBarBehavior.floating,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
    ),

    // ── Dialog ────────────────────────────────────────────────
    dialogTheme: DialogThemeData(
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(24)),
    ),
  );
}
