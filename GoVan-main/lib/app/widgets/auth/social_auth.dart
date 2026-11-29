import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import '../../theme/auth_theme.dart';

class AuthOrDivider extends StatelessWidget {
  const AuthOrDivider({super.key, this.label = 'or continue with'});
  final String label;

  @override
  Widget build(BuildContext context) {
    const line = Expanded(
      child: Divider(color: AuthColors.fieldBorder, thickness: 1, height: 1),
    );
    return Row(
      children: [
        line,
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 12),
          child: Text(label, style: AuthText.caption),
        ),
        line,
      ],
    );
  }
}

/// Facebook / Google / Apple circular buttons. [onTap] receives the provider
/// name so the caller can wire real social sign-in later.
class SocialAuthRow extends StatelessWidget {
  const SocialAuthRow({super.key, required this.onTap});
  final void Function(String provider) onTap;

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        _SocialCircle(
          onTap: () => onTap('Facebook'),
          child: const Icon(Icons.facebook, color: Color(0xFF1877F2), size: 26),
        ),
        const SizedBox(width: 16),
        _SocialCircle(
          onTap: () => onTap('Google'),
          child: Text(
            'G',
            style: GoogleFonts.poppins(
              fontSize: 22,
              fontWeight: FontWeight.w700,
              color: const Color(0xFFEA4335),
            ),
          ),
        ),
        const SizedBox(width: 16),
        _SocialCircle(
          onTap: () => onTap('Apple'),
          child: const Icon(Icons.apple, color: Colors.black, size: 26),
        ),
      ],
    );
  }
}

class _SocialCircle extends StatelessWidget {
  const _SocialCircle({required this.child, required this.onTap});
  final Widget child;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => Material(
    color: Colors.white,
    shape: const CircleBorder(side: BorderSide(color: AuthColors.fieldBorder)),
    child: InkWell(
      customBorder: const CircleBorder(),
      onTap: onTap,
      child: SizedBox(width: 54, height: 54, child: Center(child: child)),
    ),
  );
}
