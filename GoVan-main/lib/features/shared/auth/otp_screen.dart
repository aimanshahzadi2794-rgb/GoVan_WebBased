import 'dart:async';
import 'package:flutter/material.dart';
import '../../../app/theme/auth_theme.dart';
import '../../../app/widgets/auth/auth_button.dart';
import '../../../app/widgets/auth/auth_scaffold.dart';
import '../../../app/widgets/auth/otp_input.dart';
import '../api_auth.dart';
import '../design_system.dart';
import 'auth_extras_service.dart';

class OtpScreen extends StatefulWidget {
  const OtpScreen({super.key, required this.phone, this.service});
  final String phone;
  final AuthExtrasService? service;

  @override
  State<OtpScreen> createState() => _OtpScreenState();
}

class _OtpScreenState extends State<OtpScreen> {
  static const _resendSeconds = 30;
  static const _length = 6;

  final _code = TextEditingController();
  final _focus = FocusNode();
  Timer? _timer;
  int _seconds = _resendSeconds;
  bool _loading = false;
  String? _error;

  AuthExtrasService get _service => widget.service ?? authExtras;

  @override
  void initState() {
    super.initState();
    _startTimer();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) _focus.requestFocus();
    });
  }

  @override
  void dispose() {
    _timer?.cancel();
    _code.dispose();
    _focus.dispose();
    super.dispose();
  }

  void _startTimer() {
    _timer?.cancel();
    setState(() => _seconds = _resendSeconds);
    _timer = Timer.periodic(const Duration(seconds: 1), (t) {
      if (!mounted) return t.cancel();
      if (_seconds <= 1) {
        t.cancel();
        setState(() => _seconds = 0);
      } else {
        setState(() => _seconds--);
      }
    });
  }

  Future<void> _verify() async {
    if (_loading) return;
    if (_code.text.length != _length) {
      setState(() => _error = 'Enter the $_length-digit code');
      return;
    }
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      await _service.verifyOtp(widget.phone, _code.text);
      if (!mounted) return;
      final messenger = ScaffoldMessenger.of(context);
      Navigator.of(context).popUntil((r) => r.isFirst);
      // TODO: continue the real flow here (e.g. link phone / sign in).
      messenger.showSnackBar(
        const SnackBar(content: Text('Phone number verified')),
      );
    } on ApiFailure catch (e) {
      if (mounted) setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _resend() async {
    if (_seconds > 0 || _loading) return;
    try {
      await _service.sendOtp(widget.phone);
      if (!mounted) return;
      _code.clear();
      setState(() => _error = null);
      _startTimer();
      showDemoMessage(context, 'A new code was sent');
    } on ApiFailure catch (e) {
      if (mounted) setState(() => _error = e.message);
    }
  }

  @override
  Widget build(BuildContext context) {
    return AuthScaffold(
      title: 'Verification Code',
      subtitle: 'Enter the 6-digit code we sent to\n${widget.phone}',
      onBack: () => Navigator.maybePop(context),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          OtpInput(
            controller: _code,
            focusNode: _focus,
            hasError: _error != null,
            enabled: !_loading,
            onChanged: (v) {
              if (_error != null) setState(() => _error = null);
              if (v.length == _length) _verify();
            },
          ),
          if (_error != null) ...[
            const SizedBox(height: 12),
            Text(
              _error!,
              textAlign: TextAlign.center,
              style: const TextStyle(color: AuthColors.error, fontSize: 13),
            ),
          ],
          const SizedBox(height: 24),
          AuthButton(label: 'Verify', isLoading: _loading, onPressed: _verify),
          const SizedBox(height: 18),
          Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Text("Didn't get the code? ", style: AuthText.caption),
              GestureDetector(
                onTap: _seconds == 0 ? _resend : null,
                child: Text(
                  _seconds == 0 ? 'Resend' : 'Resend in ${_seconds}s',
                  style: _seconds == 0
                      ? AuthText.link
                      : AuthText.caption.copyWith(fontWeight: FontWeight.w600),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}
