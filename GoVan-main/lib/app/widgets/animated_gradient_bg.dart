import 'package:flutter/material.dart';
import '../theme/govan_colors.dart';

/// Full-screen animated gradient background for splash, login hero, etc.
///
/// Uses a subtle shimmer effect with [AnimationController] to give life
/// to otherwise static gradient screens.
class AnimatedGradientBg extends StatefulWidget {
  const AnimatedGradientBg({super.key, required this.child});

  final Widget child;

  @override
  State<AnimatedGradientBg> createState() => _AnimatedGradientBgState();
}

class _AnimatedGradientBgState extends State<AnimatedGradientBg>
    with SingleTickerProviderStateMixin {
  late final AnimationController _controller;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(
      vsync: this,
      duration: const Duration(seconds: 6),
    )..repeat(reverse: true);
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: _controller,
      builder: (context, child) {
        final t = _controller.value;
        return Container(
          decoration: BoxDecoration(
            gradient: LinearGradient(
              begin: Alignment.topLeft,
              end: Alignment(0.8 + t * 0.4, 1.0),
              colors: [
                GoVanColors.navy,
                Color.lerp(
                  const Color(0xFF134E6F),
                  const Color(0xFF0F3D5E),
                  t,
                )!,
                Color.lerp(GoVanColors.teal, const Color(0xFF0A5C5A), t)!,
              ],
              stops: [0.0, 0.45 + t * 0.1, 1.0],
            ),
          ),
          child: child,
        );
      },
      child: widget.child,
    );
  }
}
