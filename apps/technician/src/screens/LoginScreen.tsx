import React, { useState } from 'react';
import { View, Text, TextInput, TouchableOpacity, StyleSheet, KeyboardAvoidingView, Platform, ActivityIndicator, Alert } from 'react-native';
import { StackNavigationProp } from '@react-navigation/stack';
import { RootStackParamList } from '../types';
import { useAuth } from '../providers/AuthProvider';
import { api } from '../api/client';

type LoginScreenNavigationProp = StackNavigationProp<RootStackParamList, 'Login'>;

interface Props {
  navigation: LoginScreenNavigationProp;
}

export default function LoginScreen({ navigation }: Props) {
  const [email, setEmail] = useState('');
  const [tenantId, setTenantId] = useState('');
  const [role, setRole] = useState<'Technician' | 'CrewLeader'>('Technician');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [isForgotPassword, setIsForgotPassword] = useState(false);
  
  const { login } = useAuth();

  const handleLogin = async () => {
    if (!email || !tenantId) return;
    setLoading(true);
    setError('');
    try {
      await login(email, role, tenantId);
      navigation.replace('Home');
    } catch (e: any) {
      setError(e.message || 'Login failed');
    } finally {
      setLoading(false);
    }
  };

  const handleResetPassword = async () => {
    if (!email) {
      setError('Please enter your email');
      return;
    }
    setLoading(true);
    setError('');
    try {
      await api.forgotPassword(email);
      Alert.alert('Success', 'Password reset instructions sent to your email.');
      setIsForgotPassword(false);
    } catch (e: any) {
      setError(e.message || 'Failed to send reset email');
    } finally {
      setLoading(false);
    }
  };

  return (
    <KeyboardAvoidingView 
      behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
      style={styles.container}
    >
      <View className="flex-1 justify-center px-8 bg-[#0b0f19] w-full">
        <Text style={styles.title}>ArborAI</Text>
        <Text style={styles.subtitle}>{isForgotPassword ? 'Reset Password' : 'Technician Field App'}</Text>

        {error ? <Text style={styles.errorText}>{error}</Text> : null}

        <TextInput
          placeholder="Operator Email"
          placeholderTextColor="#9ca3af"
          value={email}
          onChangeText={setEmail}
          style={styles.input}
          autoCapitalize="none"
          keyboardType="email-address"
        />

        {!isForgotPassword && (
          <>
            <TextInput
              placeholder="Tenant ID (UUID)"
              placeholderTextColor="#9ca3af"
              value={tenantId}
              onChangeText={setTenantId}
              style={styles.input}
              autoCapitalize="none"
            />

            <View style={styles.roleContainer}>
              <TouchableOpacity 
                style={[styles.roleBtn, role === 'Technician' && styles.roleBtnActive]}
                onPress={() => setRole('Technician')}
              >
                <Text style={styles.roleText}>Technician</Text>
              </TouchableOpacity>
              <TouchableOpacity 
                style={[styles.roleBtn, role === 'CrewLeader' && styles.roleBtnActive]}
                onPress={() => setRole('CrewLeader')}
              >
                <Text style={styles.roleText}>Crew Leader</Text>
              </TouchableOpacity>
            </View>
          </>
        )}

        <TouchableOpacity 
          style={styles.loginBtn} 
          onPress={isForgotPassword ? handleResetPassword : handleLogin}
          disabled={loading}
        >
          {loading ? (
            <ActivityIndicator color="#0b0f19" />
          ) : (
            <Text style={styles.loginBtnText}>
              {isForgotPassword ? 'Send Reset Link' : 'Access Dashboard'}
            </Text>
          )}
        </TouchableOpacity>

        <TouchableOpacity 
          style={styles.switchModeBtn}
          onPress={() => {
            setIsForgotPassword(!isForgotPassword);
            setError('');
          }}
        >
          <Text style={styles.switchModeText}>
            {isForgotPassword ? 'Back to Login' : 'Forgot Password?'}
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
    alignItems: 'center',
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
  roleContainer: {
    flexDirection: 'row',
    gap: 12,
    marginBottom: 24,
  },
  roleBtn: {
    flex: 1,
    backgroundColor: '#161b26',
    borderWidth: 1,
    borderColor: '#1f2937',
    borderRadius: 8,
    padding: 12,
    alignItems: 'center',
  },
  roleBtnActive: {
    borderColor: '#10b981',
    backgroundColor: 'rgba(16, 185, 129, 0.1)',
  },
  roleText: {
    color: 'white',
    fontWeight: '600',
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
