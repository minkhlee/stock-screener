class ApiConfig {
  /// Android emulator -> host machine. Change for physical device / iOS.
  static const String baseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://10.0.2.2:8000',
  );
}
