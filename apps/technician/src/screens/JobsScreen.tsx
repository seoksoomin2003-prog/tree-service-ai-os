import React from 'react';
import { View, Text, FlatList, TouchableOpacity, StyleSheet, SafeAreaView, ActivityIndicator } from 'react-native';
import { StackNavigationProp } from '@react-navigation/stack';
import { RootStackParamList, Job } from '../types';
import { useClient, useGetJobs } from '../hooks/useJobs';
import { useAuth } from '../providers/AuthProvider';
import { getErrorMessage } from '../api/client';
import { normalizeStatus, STATUS_LABEL } from '../utils/job';

type JobsScreenNavigationProp = StackNavigationProp<RootStackParamList, 'Home'>;

interface Props {
  navigation: JobsScreenNavigationProp;
}

function formatSchedule(value: string | null) {
  if (!value) return null;
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? null : date.toLocaleString();
}

function JobCard({ job, onPress }: { job: Job; onPress: () => void }) {
  const { data: client } = useClient(job.client_id);
  const status = normalizeStatus(job.status);
  const schedule = formatSchedule(job.scheduled_at);

  return (
    <TouchableOpacity style={styles.card} onPress={onPress}>
      <View style={styles.cardHeader}>
        <Text style={styles.cardTitle}>{job.title}</Text>
        <Text style={[
          styles.badge,
          status === 'completed' ? styles.badgeSuccess : styles.badgeProgress
        ]}>{STATUS_LABEL[status]}</Text>
      </View>
      <Text style={styles.cardText}>Client: {client?.name ?? '…'}</Text>
      {schedule ? <Text style={styles.cardText}>🗓 {schedule}</Text> : null}
      <Text style={styles.cardLocation}>📍 {job.location || 'No location provided'}</Text>
    </TouchableOpacity>
  );
}

export default function JobsScreen({ navigation }: Props) {
  const { data: jobs, isLoading, isError, error, refetch, isRefetching } = useGetJobs();
  const { user, logout } = useAuth();

  if (isLoading) {
    return (
      <View style={[styles.container, { justifyContent: 'center', alignItems: 'center' }]}>
        <ActivityIndicator size="large" color="#10b981" />
      </View>
    );
  }

  return (
    <SafeAreaView style={styles.container}>
      <View style={styles.header}>
        <View style={{ flex: 1 }}>
          <Text style={styles.headerTitle}>Daily Dispatches</Text>
          <Text style={styles.headerSub}>{user ? `${user.name || user.email} · ${user.role}` : 'Crew Allocation Plan'}</Text>
        </View>
        <TouchableOpacity onPress={logout} style={styles.logoutBtn}>
          <Text style={styles.logoutText}>Sign out</Text>
        </TouchableOpacity>
      </View>

      {isError && !jobs ? (
        <View style={{ padding: 20 }}>
          <Text style={{ color: 'red', textAlign: 'center' }}>{getErrorMessage(error, 'Failed to load jobs.')}</Text>
          <TouchableOpacity onPress={() => refetch()} style={{ marginTop: 10 }}>
            <Text style={{ color: '#10b981', textAlign: 'center' }}>Retry</Text>
          </TouchableOpacity>
        </View>
      ) : (
        <FlatList
          data={jobs}
          renderItem={({ item }) => (
            <JobCard job={item} onPress={() => navigation.navigate('JobDetails', { jobId: item.id })} />
          )}
          keyExtractor={(item) => item.id}
          contentContainerStyle={styles.list}
          refreshing={isRefetching}
          onRefresh={refetch}
          ListEmptyComponent={<Text style={styles.empty}>No jobs yet.</Text>}
        />
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#0b0f19',
  },
  header: {
    padding: 24,
    borderBottomWidth: 1,
    borderBottomColor: '#1f2937',
    flexDirection: 'row',
    alignItems: 'center',
  },
  headerTitle: {
    fontSize: 28,
    fontWeight: '900',
    color: 'white',
  },
  headerSub: {
    fontSize: 14,
    color: '#9ca3af',
    marginTop: 4,
  },
  logoutBtn: {
    paddingVertical: 8,
    paddingHorizontal: 12,
    borderRadius: 8,
    borderWidth: 1,
    borderColor: '#1f2937',
  },
  logoutText: {
    color: '#9ca3af',
    fontWeight: '600',
  },
  list: {
    padding: 24,
    gap: 16,
  },
  empty: {
    color: '#6b7280',
    textAlign: 'center',
    marginTop: 40,
  },
  card: {
    backgroundColor: '#161b26',
    borderWidth: 1,
    borderColor: '#1f2937',
    borderRadius: 16,
    padding: 20,
  },
  cardHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 8,
  },
  cardTitle: {
    fontSize: 18,
    fontWeight: '700',
    color: 'white',
    flex: 1,
  },
  cardText: {
    fontSize: 14,
    color: '#d1d5db',
    marginBottom: 8,
  },
  cardLocation: {
    fontSize: 12,
    color: '#9ca3af',
  },
  badge: {
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 12,
    fontSize: 11,
    fontWeight: '700',
  },
  badgeSuccess: {
    backgroundColor: 'rgba(16, 185, 129, 0.1)',
    color: '#10b981',
  },
  badgeProgress: {
    backgroundColor: 'rgba(245, 158, 11, 0.1)',
    color: '#f59e0b',
  }
});
