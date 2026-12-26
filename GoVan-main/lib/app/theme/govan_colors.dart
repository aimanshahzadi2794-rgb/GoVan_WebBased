import 'package:flutter/material.dart';

/// GoVan brand palette — single source of truth.
///
/// Usage: `GoVanColors.navy`, `GoVanColors.teal`, etc.
/// These replace the loose colors scattered across legacy screens.
class GoVanColors {
  GoVanColors._();

  // ── Core brand ──────────────────────────────────────────────
  static const navy = Color(0xFF102A43); // Deep navy
  static const brandBlue = Color(0xFF0093E0);
  static const brandTeal = Color(0xFF00C2C9);
  static const brandPrimary = Color(0xFF0077B5);
  static const teal = Color(0xFF0D9488); // Primary accent
  static const sky = Color(0xFF38BDF8); // Interactive / links
  static const amber = Color(0xFFF5B544); // Warning / pending
  static const canvas = Color(0xFFF5F8FC); // Background
  static const white = Color(0xFFFFFFFF); // Surface

  // ── Semantic ────────────────────────────────────────────────
  static const ink = Color(0xFF14263D); // Primary text
  static const muted = Color(0xFF6E7C8F); // Secondary text
  static const line = Color(0xFFE4EAF1); // Dividers / borders
  static const error = Color(0xFFDA5C61); // Errors / danger
  static const success = teal;

  // ── Backward-compatible aliases ─────────────────────────────
  static const blue = sky; // legacy: GoVanColors.blue
  static const red = error; // legacy: GoVanColors.red

  // ── Gradient stops ──────────────────────────────────────────
  static const brandGradient = LinearGradient(
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
    colors: [brandBlue, brandTeal],
  );

  static const splashGradient = LinearGradient(
    begin: Alignment.topCenter,
    end: Alignment.bottomCenter,
    colors: [navy, Color(0xFF0F3D5E), Color(0xFF0A5C5A)],
    stops: [0.0, 0.5, 1.0],
  );

  // ── Tinted surfaces (for cards, chips, etc.) ────────────────
  static Color tealSurface = teal.withValues(alpha: .08);
  static Color skySurface = sky.withValues(alpha: .08);
  static Color amberSurface = amber.withValues(alpha: .10);
  static Color errorSurface = error.withValues(alpha: .08);
  static Color navySurface = navy.withValues(alpha: .06);
}
