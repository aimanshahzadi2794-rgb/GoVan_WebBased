import 'package:flutter/material.dart';
import '../theme/govan_colors.dart';

/// Premium GoVan button with ink splash, loading state, and icon support.
class GoVanButton extends StatelessWidget {
  const GoVanButton({
    super.key,
    required this.label,
    required this.onPressed,
    this.icon,
    this.isLoading = false,
    this.variant = GoVanButtonVariant.filled,
    this.isFullWidth = true,
    this.color,
  });

  final String label;
  final VoidCallback? onPressed;
  final IconData? icon;
  final bool isLoading;
  final GoVanButtonVariant variant;
  final bool isFullWidth;
  final Color? color;

  @override
  Widget build(BuildContext context) {
    final child = isLoading
        ? const SizedBox(
            width: 20,
            height: 20,
            child: CircularProgressIndicator(
              strokeWidth: 2.5,
              color: GoVanColors.white,
            ),
          )
        : icon != null
        ? Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(icon, size: 18),
              const SizedBox(width: 8),
              Text(label),
            ],
          )
        : Text(label);

    final button = switch (variant) {
      GoVanButtonVariant.filled => FilledButton(
        onPressed: isLoading ? null : onPressed,
        style: color != null
            ? FilledButton.styleFrom(backgroundColor: color)
            : null,
        child: child,
      ),
      GoVanButtonVariant.outlined => OutlinedButton(
        onPressed: isLoading ? null : onPressed,
        child: child,
      ),
      GoVanButtonVariant.text => TextButton(
        onPressed: isLoading ? null : onPressed,
        child: child,
      ),
      GoVanButtonVariant.tonal => FilledButton.tonal(
        onPressed: isLoading ? null : onPressed,
        child: child,
      ),
    };

    if (isFullWidth) {
      return SizedBox(width: double.infinity, child: button);
    }
    return button;
  }
}

enum GoVanButtonVariant { filled, outlined, text, tonal }
