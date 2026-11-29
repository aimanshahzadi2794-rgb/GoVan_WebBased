import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../../theme/auth_theme.dart';

/// 6-box OTP entry. One invisible TextField drives the boxes, so paste,
/// backspace and SMS autofill all work without per-box focus juggling.
class OtpInput extends StatelessWidget {
  const OtpInput({
    super.key,
    required this.controller,
    required this.focusNode,
    this.length = 6,
    this.onChanged,
    this.hasError = false,
    this.enabled = true,
  });

  final TextEditingController controller;
  final FocusNode focusNode;
  final int length;
  final ValueChanged<String>? onChanged;
  final bool hasError;
  final bool enabled;

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: Listenable.merge([controller, focusNode]),
      builder: (context, _) {
        final text = controller.text;
        final activeIndex = text.length >= length ? length - 1 : text.length;
        return GestureDetector(
          behavior: HitTestBehavior.opaque,
          onTap: enabled ? focusNode.requestFocus : null,
          child: Stack(
            children: [
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  for (var i = 0; i < length; i++)
                    _box(
                      char: i < text.length ? text[i] : '',
                      active: focusNode.hasFocus && i == activeIndex,
                    ),
                ],
              ),
              Positioned.fill(
                child: Opacity(
                  opacity: 0,
                  child: TextField(
                    controller: controller,
                    focusNode: focusNode,
                    enabled: enabled,
                    keyboardType: TextInputType.number,
                    maxLength: length,
                    autofillHints: const [AutofillHints.oneTimeCode],
                    inputFormatters: [FilteringTextInputFormatter.digitsOnly],
                    enableInteractiveSelection: false,
                    showCursor: false,
                    onTap: () => controller.selection = TextSelection.collapsed(
                      offset: controller.text.length,
                    ),
                    onChanged: onChanged,
                    decoration: const InputDecoration(
                      counterText: '',
                      border: InputBorder.none,
                    ),
                  ),
                ),
              ),
            ],
          ),
        );
      },
    );
  }

  Widget _box({required String char, required bool active}) {
    final borderColor = hasError
        ? AuthColors.error
        : active
        ? AuthColors.primary
        : AuthColors.fieldBorder;
    return AnimatedContainer(
      duration: const Duration(milliseconds: 150),
      width: 46,
      height: 58,
      alignment: Alignment.center,
      decoration: BoxDecoration(
        color: AuthColors.field,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: borderColor, width: active ? 1.8 : 1),
      ),
      child: Text(
        char,
        style: AuthText.title.copyWith(fontSize: 22, height: 1),
      ),
    );
  }
}
