import React from 'react';
import { View, Text, FlatList, TouchableOpacity, StyleSheet, SafeAreaView, ActivityIndicator } from 'react-native';
import { StackNavigationProp } from '@react-navigation/stack';
import { RootStackParamList, Job } from '../types';
import { useGetJobs } from '../hooks/useJobs';

type JobsScreenNavigationProp = StackNavigationProp<RootStackParamList, 'Home'>;

interface Props {
  navigation: JobsScreenNavigationProp;
}

export default function JobsScreen({ navigation }: Props) {
  const { data: jobs, isLoading, isError, refetch } = useGetJobs();

  if (isLoading) {
    return (
      <View style={[styles.container, { justifyContent: 'center', alignItems: 'center' }]}>
        <ActivityIndicator size="large" color="#10b981" />
      </View>
    );
  }

  const renderJobItem = ({ item }: { item: Job }) => (
    <TouchableOpacity 
      style={styles.card}
      onClick={() => navigation.navigate('JobDetails', { jobId: item.id })}
    >
      <View style={styles.cardHeader}>
        <Text style={styles.cardTitle}>{item.title}</Text>
        <Text style={[
          styles.badge, 
          item.status === 'Completed' ? styles.badgeSuccess : styles.badgeProgress
        ]}>{item.status}</Text>
      </View>
      <Text style={styles.cardText}>Client: {item.clientName}</Text>
      <Text style={styles.cardLocation}>📍 {item.location}</Text>
    </TouchableOpacity>
  );

  return (
    <SafeAreaView style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.headerTitle}>Daily Dispatches</Text>
        <Text style={styles.headerSub}>Crew Allocation Plan</Text>
      </View>
      
      {isError ? (
        <View style={{ padding: 20 }}>
          <Text style={{ color: 'red', textAlign: 'center' }}>Failed to load jobs. Check network connection.</Text>
          <TouchableOpacity onPress={() => refetch()} style={{ marginTop: 10 }}>
            <Text style={{ color: '#10b981', textAlign: 'center' }}>Retry</Text>
          </TouchableOpacity>
        </View>
      ) : (
        <FlatList
          data={jobs}
          renderItem={renderJobItem}
          keyExtractor={(item) => item.id}
          contentContainerStyle={styles.list}
          refreshing={isLoading}
          onRefresh={refetch}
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
  list: {
    padding: 24,
    gap: 16,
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
