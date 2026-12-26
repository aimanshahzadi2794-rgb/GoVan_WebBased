import 'package:flutter/material.dart';
import '../theme/govan_colors.dart';

/// Official GoVan logo asset integration point.
///
/// Defaults to the supplied GoVan brand image at
/// `assets/images/govan_logo_mark.png`, cropped from the supplied logo.
/// Pass [assetPath] as `null` (or override it)
/// to render an alternative asset or the neutral fallback badge.
const String kGoVanOfficialLogoAsset = 'assets/images/govan_logo_mark.png';

enum GoVanLogoSize { small, medium, large }

/// Reusable GoVan logo integration widget.
class GoVanLogo extends StatelessWidget {
  const GoVanLogo({
    super.key,
    this.size = GoVanLogoSize.medium,
    this.showText = false,
    this.brightness = Brightness.dark,
    this.assetPath = kGoVanOfficialLogoAsset,
  });

  final GoVanLogoSize size;
  final bool showText;

  /// Set [brightness] to [Brightness.dark] on light backgrounds,
  /// and [Brightness.light] on dark/gradient backgrounds.
  final Brightness brightness;

  /// Optional asset path for the official GoVan logo.
  final String? assetPath;

  double get _dimension => switch (size) {
    GoVanLogoSize.small => 34.0,
    GoVanLogoSize.medium => 64.0,
    GoVanLogoSize.large => 136.0,
  };

  double get _iconSize => switch (size) {
    GoVanLogoSize.small => 18.0,
    GoVanLogoSize.medium => 28.0,
    GoVanLogoSize.large => 46.0,
  };

  double get _radius => switch (size) {
    GoVanLogoSize.small => 10.0,
    GoVanLogoSize.medium => 18.0,
    GoVanLogoSize.large => 32.0,
  };

  bool get _isLight => brightness == Brightness.light;

  @override
  Widget build(BuildContext context) {
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        _logoMark(),
        if (showText) ...[
          SizedBox(height: size == GoVanLogoSize.large ? 16 : 10),
          _logoText(),
        ],
      ],
    );
  }

  Widget _logoMark() {
    final path = assetPath;
    if (path != null && path.isNotEmpty) {
      return Semantics(
        label: 'GoVan logo',
        child: Container(
          width: _dimension,
          height: _dimension,
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(_radius),
            border: Border.all(
              color: _isLight
                  ? GoVanColors.white.withValues(alpha: .35)
                  : GoVanColors.line,
              width: size == GoVanLogoSize.large ? 2 : 1,
            ),
            boxShadow: [
              BoxShadow(
                color: (_isLight ? GoVanColors.sky : GoVanColors.navy)
                    .withValues(alpha: _isLight ? .24 : .16),
                blurRadius: size == GoVanLogoSize.large ? 28 : 12,
                offset: Offset(0, size == GoVanLogoSize.large ? 10 : 4),
              ),
            ],
          ),
          child: ClipRRect(
            borderRadius: BorderRadius.circular(_radius - 1),
            child: Image.asset(
              path,
              width: _dimension,
              height: _dimension,
              fit: BoxFit.cover,
              errorBuilder: (_, __, ___) => _placeholderSlot(),
            ),
          ),
        ),
      );
    }
    return _placeholderSlot();
  }

  Widget _placeholderSlot() => Semantics(
    label: 'GoVan logo',
    child: Container(
      width: _dimension,
      height: _dimension,
      decoration: BoxDecoration(
        color: _isLight
            ? GoVanColors.white.withValues(alpha: .16)
            : GoVanColors.navy,
        borderRadius: BorderRadius.circular(_radius),
        border: Border.all(
          color: _isLight
              ? GoVanColors.white.withValues(alpha: .28)
              : GoVanColors.teal.withValues(alpha: .25),
          width: _isLight ? 1.5 : 1,
        ),
        boxShadow: _isLight
            ? [
                BoxShadow(
                  color: GoVanColors.sky.withValues(alpha: .18),
                  blurRadius: 24,
                  spreadRadius: 2,
                ),
              ]
            : [
                BoxShadow(
                  color: GoVanColors.navy.withValues(alpha: .22),
                  blurRadius: 14,
                  offset: const Offset(0, 5),
                ),
              ],
      ),
      child: Icon(
        Icons.route_rounded,
        color: _isLight ? GoVanColors.white : GoVanColors.sky,
        size: _iconSize,
      ),
    ),
  );

  Widget _logoText() => Text.rich(
    TextSpan(
      children: [
        TextSpan(
          text: 'Go',
          style: TextStyle(
            color: _isLight ? GoVanColors.white : GoVanColors.navy,
            fontSize: size == GoVanLogoSize.large ? 34 : 22,
            fontWeight: FontWeight.w900,
            letterSpacing: -0.6,
          ),
        ),
        TextSpan(
          text: 'Van',
          style: TextStyle(
            color: _isLight ? GoVanColors.sky : GoVanColors.teal,
            fontSize: size == GoVanLogoSize.large ? 34 : 22,
            fontWeight: FontWeight.w900,
            letterSpacing: -0.6,
          ),
        ),
      ],
    ),
  );
}
