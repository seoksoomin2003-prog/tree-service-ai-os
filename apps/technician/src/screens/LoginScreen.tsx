import React, { useState } from 'react';
import { View, Text, TextInput, TouchableOpacity, StyleSheet, KeyboardAvoidingView, Platform, ActivityIndicator, Alert } from 'react-native';
import { StackNavigationProp } from '@react-navigation/stack';
import { RootStackParamList } from '../types';
import { useAuth } from '../providers/AuthProvider';
import { api, getErrorMessage } from '../api/client';

type LoginScreenNavigationProp = StackNavigationProp<RootStackParamList, 'Login'>;

interface Props {
  navigation: LoginScreenNavigationProp;
}

export default function LoginScreen(_props: Props) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [mfaToken, setMfaToken] = useState<string | null>(null);
  const [mfaCode, setMfaCode] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [isForgotPassword, setIsForgotPassword] = useState(false);

  const { login, verifyMfa } = useAuth();

  // On success the navigator swaps to the signed-in screens by itself.
  const handleLogin = async () => {
    if (!email.trim() || !password) {
      setError('Please enter your email and password');
      return;
    }
    setLoading(true);
    setError('');
    try {
      const result = await login(email.trim(), password);
      if (result.status === 'mfa_required') {
        setMfaToken(result.mfaToken);
        setMfaCode('');
      }
    } catch (e) {
      setError(getErrorMessage(e, 'Login failed'));
    } finally {
      setLoading(false);
    }
  };

  const handleVerifyMfa = async () => {
    if (!mfaToken || !mfaCode.trim()) {
      setError('Please enter your verification code');
      return;
    }
    setLoading(true);
    setError('');
    try {
      await verifyMfa(mfaToken, mfaCode.trim());
    } catch (e) {
      setError(getErrorMessage(e, 'Verification failed'));
    } finally {
      setLoading(false);
    }
  };

  const handleResetPassword = async () => {
    if (!email.trim()) {
      setError('Please enter your email');
      return;
    }
    setLoading(true);
    setError('');
    try {
      await api.forgotPassword(email.trim());
      Alert.alert('Check your email', 'If an account matches, a reset link has been sent.');
      setIsForgotPassword(false);
    } catch (e) {
      setError(getErrorMessage(e, 'Failed to send reset email'));
    } finally {
      setLoading(false);
    }
  };

  const isMfaStep = mfaToken !== null;
  const subtitle = isMfaStep ? 'Two-Step Verification' : isForgotPassword ? 'Reset Password' : 'Technician Field App';
  const submitLabel = isMfaStep ? 'Verify' : isForgotPassword ? 'Send Reset Link' : 'Sign In';
  const onSubmit = isMfaStep ? handleVerifyMfa : isForgotPassword ? handleResetPassword : handleLogin;

  return (
    <KeyboardAvoidingView
      behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
      style={styles.container}
    >
      <View style={styles.form}>
        <Text style={styles.title}>ArborAI</Text>
        <Text style={styles.subtitle}>{subtitle}</Text>

        {error ? <Text style={styles.errorText}>{error}</Text> : null}

        {isMfaStep ? (
          <TextInput
            placeholder="Authenticator or backup code"
            placeholderTextColor="#9ca3af"
            value={mfaCode}
            onChangeText={setMfaCode}
            style={styles.input}
            autoCapitalize="none"
            autoCorrect={false}
          />
        ) : (
          <>
            <TextInput
              placeholder="Email"
              placeholderTextColor="#9ca3af"
              value={email}
              onChangeText={setEmail}
              style={styles.input}
              autoCapitalize="none"
              autoCorrect={false}
              keyboardType="email-address"
            />

            {!isForgotPassword && (
              <TextInput
                placeholder="Password"
                placeholderTextColor="#9ca3af"
                value={password}
                onChangeText={setPassword}
                style={styles.input}
                autoCapitalize="none"
                autoCorrect={false}
                secureTextEntry
                onSubmitEditing={handleLogin}
              />
            )}
          </>
        )}

        <TouchableOpacity
          style={styles.loginBtn}
          onPress={onSubmit}
          disabled={loading}
        >
          {loading ? (
            <ActivityIndicator color="#0b0f19" />
          ) : (
            <Text style={styles.loginBtnText}>{submitLabel}</Text>
          )}
        </TouchableOpacity>

        <TouchableOpacity
          style={styles.switchModeBtn}
          onPress={() => {
            if (isMfaStep) setMfaToken(null);
            else setIsForgotPassword(!isForgotPassword);
            setError('');
          }}
        >
          <Text style={styles.switchModeText}>
            {isMfaStep || isForgotPassword ? 'Back to Login' : 'Forgot Password?'}
          </Text>
        </TouchableOpacity>
      </View>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#0b0f19',
    justifyContent: 'center',
  },
  form: {
    width: '100%',
    paddingHorizontal: 32,
  },
  title: {
    fontSize: 42,
    fontWeight: '900',
    color: '#10b981',
    textAlign: 'center',
    marginBottom: 4,
  },
  subtitle: {
    fontSize: 16,
    color: '#9ca3af',
    textAlign: 'center',
    marginBottom: 40,
  },
  input: {
    backgroundColor: '#161b26',
    borderWidth: 1,
    borderColor: '#1f2937',
    borderRadius: 12,
    padding: 16,
    color: 'white',
    fontSize: 16,
    marginBottom: 16,
  },
  loginBtn: {
    backgroundColor: '#10b981',
    borderRadius: 12,
    padding: 18,
    alignItems: 'center',
  },
  loginBtnText: {
    color: '#0b0f19',
    fontSize: 16,
    fontWeight: '800',
  },
  errorText: {
    color: '#ef4444',
    textAlign: 'center',
    marginBottom: 16,
    fontWeight: '600',
  },
  switchModeBtn: {
    marginTop: 20,
    alignItems: 'center',
  },
  switchModeText: {
    color: '#10b981',
    fontSize: 14,
    fontWeight: '600',
  }
});
