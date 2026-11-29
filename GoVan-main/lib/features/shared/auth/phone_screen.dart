import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../../../app/theme/auth_theme.dart';
import '../../../app/widgets/auth/auth_button.dart';
import '../../../app/widgets/auth/auth_field.dart';
import '../../../app/widgets/auth/auth_scaffold.dart';
import '../api_auth.dart';
import '../design_system.dart';
import 'auth_extras_service.dart';
import 'otp_screen.dart';

class _Country {
  const _Country(this.flag, this.name, this.dial);
  final String flag, name, dial;
}

const _countries = [
  _Country('🇵🇰', 'Pakistan', '+92'),
  _Country('🇮🇳', 'India', '+91'),
  _Country('🇺🇸', 'United States', '+1'),
  _Country('🇬🇧', 'United Kingdom', '+44'),
  _Country('🇦🇪', 'United Arab Emirates', '+971'),
  _Country('🇸🇦', 'Saudi Arabia', '+966'),
];

class PhoneScreen extends StatefulWidget {
  const PhoneScreen({super.key, this.service});
  final AuthExtrasService? service;

  @override
  State<PhoneScreen> createState() => _PhoneScreenState();
}

class _PhoneScreenState extends State<PhoneScreen> {
  final _form = GlobalKey<FormState>();
  final _phone = TextEditingController();
  _Country _country = _countries.first;
  bool _loading = false;
  String? _error;

  AuthExtrasService get _service => widget.service ?? authExtras;

  @override
  void dispose() {
    _phone.dispose();
    super.dispose();
  }

  String get _fullNumber {
    final digits = _phone.text.replaceAll(RegExp(r'\D'), '').replaceFirst(
      RegExp(r'^0+'),
      '',
    );
    return '${_country.dial}$digits';
  }

  Future<void> _pickCountry() async {
    final picked = await showModalBottomSheet<_Country>(
      context: context,
      showDragHandle: true,
      builder: (_) => SafeArea(
        child: ListView(
          shrinkWrap: true,
          children: [
            for (final c in _countries)
              ListTile(
                leading: Text(c.flag, style: const TextStyle(fontSize: 24)),
                title: Text(c.name, style: AuthText.input),
                trailing: Text(c.dial, style: AuthText.subtitle),
                onTap: () => Navigator.pop(context, c),
              ),
          ],
        ),
      ),
    );
    if (picked != null) setState(() => _country = picked);
  }

  Future<void> _send() async {
    if (_loading || !_form.currentState!.validate()) return;
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final number = _fullNumber;
      await _service.sendOtp(number);
      if (!mounted) return;
      await Navigator.push(
        context,
        MaterialPageRoute<void>(
          builder: (_) => OtpScreen(phone: number, service: widget.service),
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
    return AuthScaffold(
      title: "What's Your Number?",
      subtitle:
          'Your phone number helps verify your identity and keep your account secure.',
      onBack: () => Navigator.maybePop(context),
      child: Form(
        key: _form,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text('Phone number', style: AuthText.label),
            const SizedBox(height: 8),
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                InkWell(
                  borderRadius: BorderRadius.circular(16),
                  onTap: _pickCountry,
                  child: Container(
                    height: 56,
                    padding: const EdgeInsets.symmetric(horizontal: 12),
                    decoration: BoxDecoration(
                      color: AuthColors.field,
                      borderRadius: BorderRadius.circular(16),
                      border: Border.all(color: AuthColors.fieldBorder),
                    ),
                    child: Row(
                      children: [
                        Text(
                          _country.flag,
                          style: const TextStyle(fontSize: 20),
                        ),
                        const SizedBox(width: 6),
                        Text(_country.dial, style: AuthText.input),
                        const Icon(
                          Icons.keyboard_arrow_down_rounded,
                          size: 20,
                          color: AuthColors.body,
                        ),
                      ],
                    ),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: AuthField(
                    controller: _phone,
                    hint: 'Enter your number',
                    keyboardType: TextInputType.phone,
                    textInputAction: TextInputAction.done,
                    autofillHints: const [AutofillHints.telephoneNumberNational],
                    inputFormatters: [
                      FilteringTextInputFormatter.allow(RegExp(r'[0-9 ]')),
                    ],
                    onFieldSubmitted: (_) => _send(),
                    validator: (v) {
                      final d = (v ?? '').replaceAll(RegExp(r'\D'), '');
                      return d.length < 7 || d.length > 12
                          ? 'Enter a valid number'
                          : null;
                    },
                  ),
                ),
              ],
            ),
            if (_error != null) ...[
              const SizedBox(height: 12),
              Text(
                _error!,
                style: const TextStyle(color: AuthColors.error, fontSize: 13),
              ),
            ],
            const SizedBox(height: 24),
            AuthButton(label: 'Send code', isLoading: _loading, onPressed: _send),
            const SizedBox(height: 14),
            Text(
              'We will text you a 6-digit code. Message and data rates may apply.',
              textAlign: TextAlign.center,
              style: AuthText.caption,
            ),
            const SizedBox(height: 8),
            // Remove once the real OTP endpoint is connected.
            TextButton(
              onPressed: () => showDemoMessage(
                context,
                'Preview mode: use code ${PreviewAuthExtrasService.previewCode}',
              ),
              child: Text('Preview mode hint', style: AuthText.link),
            ),
          ],
        ),
      ),
    );
  }
}
