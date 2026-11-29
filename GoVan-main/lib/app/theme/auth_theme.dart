import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

/// Palette + text styles used ONLY by the auth screens (login, signup, phone,
/// OTP, forgot/reset password). The global GoVan theme, splash and
/// dashboards are not affected.
class AuthColors {
  AuthColors._();

  static const primary = Color(0xFF3F72E8);
  static const heading = Color(0xFF0E1330);
  static const body = Color(0xFF8189A3);
  static const field = Color(0xFFF6F7FB);
  static const fieldBorder = Color(0xFFE5E8F2);
  static const error = Color(0xFFDA5C61);
  static const success = Color(0xFF1FA971);
  static const bgTop = Color(0xFFDFF3FF);

  static const background = LinearGradient(
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
    colors: [Color(0xFFDFF3FF), Color(0xFFCBD8FF), Color(0xFFF3F4FF)],
    stops: [0.0, 0.5, 1.0],
  );
}

class AuthText {
  AuthText._();

  static TextStyle get title => GoogleFonts.poppins(
    fontSize: 26,
    height: 1.2,
    fontWeight: FontWeight.w600,
    color: AuthColors.heading,
  );

  static TextStyle get subtitle => GoogleFonts.poppins(
    fontSize: 13.5,
    height: 1.5,
    color: AuthColors.body,
  );

  static TextStyle get label => GoogleFonts.poppins(
    fontSize: 13,
    fontWeight: FontWeight.w500,
    color: AuthColors.heading,
  );

  static TextStyle get input => GoogleFonts.poppins(
    fontSize: 14.5,
    fontWeight: FontWeight.w500,
    color: AuthColors.heading,
  );

  static TextStyle get hint =>
      GoogleFonts.poppins(fontSize: 14, color: const Color(0xFFA7ADC2));

  static TextStyle get button =>
      GoogleFonts.poppins(fontSize: 15, fontWeight: FontWeight.w600);

  static TextStyle get caption =>
      GoogleFonts.poppins(fontSize: 12, color: AuthColors.body);

  static TextStyle get link => GoogleFonts.poppins(
    fontSize: 13,
    fontWeight: FontWeight.w600,
    color: AuthColors.primary,
  );
}
