import 'package:flutter/material.dart';
import '../../../app/theme/auth_theme.dart';
import '../../../app/widgets/auth/auth_button.dart';
import '../../../app/widgets/auth/auth_field.dart';
import '../../../app/widgets/auth/auth_scaffold.dart';
import '../../../app/widgets/auth/otp_input.dart';
import '../api_auth.dart';
import 'auth_extras_service.dart';

class ResetPasswordScreen extends StatefulWidget {
  const ResetPasswordScreen({super.key, required this.email, this.service});
  final String email;
  final AuthExtrasService? service;

  @override
  State<ResetPasswordScreen> createState() => _ResetPasswordScreenState();
}

class _ResetPasswordScreenState extends State<ResetPasswordScreen> {
  final _form = GlobalKey<FormState>();
  final _code = TextEditingController();
  final _focus = FocusNode();
  final _password = TextEditingController();
  final _confirm = TextEditingController();
  bool _loading = false;
  String? _error;
  bool _codeError = false;

  AuthExtrasService get _service => widget.service ?? authExtras;

  @override
  void initState() {
    super.initState();
    _password.addListener(() => setState(() {}));
  }

  @override
  void dispose() {
    _code.dispose();
    _focus.dispose();
    _password.dispose();
    _confirm.dispose();
    super.dispose();
  }

  int get _strength {
    final p = _password.text;
    var s = 0;
    if (p.length >= 8) s++;
    if (RegExp(r'[a-z]').hasMatch(p) && RegExp(r'[A-Z]').hasMatch(p)) s++;
    if (RegExp(r'\d').hasMatch(p)) s++;
    if (RegExp(r'[^A-Za-z0-9]').hasMatch(p)) s++;
    return s;
  }

  Future<void> _submit() async {
    if (_loading) return;
    final codeOk = _code.text.length == 6;
    setState(() => _codeError = !codeOk);
    if (!_form.currentState!.validate() || !codeOk) return;
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      await _service.resetPassword(
        email: widget.email,
        code: _code.text,
        newPassword: _password.text,
      );
      if (!mounted) return;
      final messenger = ScaffoldMessenger.of(context);
      Navigator.of(context).popUntil((r) => r.isFirst);
      messenger.showSnackBar(
        const SnackBar(
          content: Text('Password updated. Sign in with your new password.'),
        ),
      );
    } on ApiFailure catch (e) {
      if (mounted) setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = _strength;
    const labels = ['Too weak', 'Weak', 'Fair', 'Good', 'Strong'];
    final colors = [
      AuthColors.fieldBorder,
      AuthColors.error,
      const Color(0xFFF5B544),
      AuthColors.primary,
      AuthColors.success,
    ];

    return AuthScaffold(
      title: 'Reset Password',
      subtitle: 'Enter the code sent to ${widget.email} and choose a new password.',
      onBack: () => Navigator.maybePop(context),
      child: Form(
        key: _form,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text('Verification code', style: AuthText.label),
            const SizedBox(height: 8),
            OtpInput(
              controller: _code,
              focusNode: _focus,
              hasError: _codeError,
              enabled: !_loading,
              onChanged: (_) {
                if (_codeError) setState(() => _codeError = false);
              },
            ),
            const SizedBox(height: 20),
            AuthField(
              controller: _password,
              label: 'New password',
              hint: 'Minimum 8 characters',
              isPassword: true,
              textInputAction: TextInputAction.next,
              autofillHints: const [AutofillHints.newPassword],
              validator: (v) => v == null || v.length < 8
                  ? 'Use at least 8 characters'
                  : null,
            ),
            const SizedBox(height: 10),
            Row(
              children: [
                for (var i = 0; i < 4; i++)
                  Expanded(
                    child: Container(
                      height: 4,
                      margin: EdgeInsets.only(right: i == 3 ? 0 : 6),
                      decoration: BoxDecoration(
                        color: i < s ? colors[s] : AuthColors.fieldBorder,
                        borderRadius: BorderRadius.circular(4),
                      ),
                    ),
                  ),
                const SizedBox(width: 10),
                Text(
                  _password.text.isEmpty ? '' : labels[s],
                  style: AuthText.caption,
                ),
              ],
            ),
            const SizedBox(height: 16),
            AuthField(
              controller: _confirm,
              label: 'Confirm password',
              isPassword: true,
              textInputAction: TextInputAction.done,
              onFieldSubmitted: (_) => _submit(),
              validator: (v) =>
                  v != _password.text ? 'Passwords do not match' : null,
            ),
            if (_error != null) ...[
              const SizedBox(height: 12),
              Text(
                _error!,
                style: const TextStyle(color: AuthColors.error, fontSize: 13),
              ),
            ],
            const SizedBox(height: 24),
            AuthButton(
              label: 'Update password',
              isLoading: _loading,
              onPressed: _submit,
            ),
          ],
        ),
      ),
    );
  }
}
