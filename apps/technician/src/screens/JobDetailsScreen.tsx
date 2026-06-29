import React, { useState } from 'react';
import { View, Text, TouchableOpacity, StyleSheet, SafeAreaView, ActivityIndicator, ScrollView, Alert } from 'react-native';
import { StackNavigationProp } from '@react-navigation/stack';
import { RouteProp } from '@react-navigation/native';
import { RootStackParamList } from '../types';
import { useJobDetail, useUpdateJobStatus } from '../hooks/useJobs';
import { api } from '../api/client';
import { offlineQueue } from '../api/offlineQueue';
import NetInfo from '@react-native-community/netinfo';
import { useMutation } from '@tanstack/react-query';
import * as ImagePicker from 'expo-image-picker';

type JobDetailsNavigationProp = StackNavigationProp<RootStackParamList, 'JobDetails'>;
type JobDetailsRouteProp = RouteProp<RootStackParamList, 'JobDetails'>;

interface Props {
  navigation: JobDetailsNavigationProp;
  route: JobDetailsRouteProp;
}

export default function JobDetailsScreen({ navigation, route }: Props) {
  const { jobId } = route.params;

  const { data: job, isLoading, isError } = useJobDetail(jobId);
  const updateJob = useUpdateJobStatus();

  const uploadPhoto = useMutation({
    mutationFn: async (uri: string) => {
      // Simulate file from uri to base64 or use uri directly in offline queue
      const netInfo = await NetInfo.fetch();
      if (!netInfo.isConnected) {
        await offlineQueue.push({
          id: Math.random().toString(),
          url: '/storage/upload',
          method: 'post',
          data: { uri, type: 'image/jpeg', name: 'photo_offline.jpg' } // In real implementation we'd read file to base64
        });
        return { success: true, offline: true };
      }
      
      // In real scenario we read base64 from uri, here we mock it
      return api.uploadJobPhotos(jobId, 'after', uri);
    },
    onSuccess: (data) => {
      if (data.offline) {
        Alert.alert("Offline", "Photo queued for upload when back online");
      } else {
        Alert.alert("Success", "Photo uploaded successfully");
      }
    }
  });

  const handlePickImage = async () => {
    let result = await ImagePicker.launchCameraAsync({
      mediaTypes: ImagePicker.MediaTypeOptions.Images,
      allowsEditing: true,
      aspect: [4, 3],
      quality: 1,
    });

    if (!result.canceled && result.assets && result.assets.length > 0) {
      uploadPhoto.mutate(result.assets[0].uri);
    }
  };

  const handleCompleteChecklist = () => {
    const defaultChecklists = ["Hazard Assessed", "Gear Secured", "Client Confirmed"];
    updateJob.mutate({ checklists: defaultChecklists, status: 'completed' });
  };

  if (isLoading) return <View style={styles.center}><ActivityIndicator size="large" color="#10b981" /></View>;
  if (isError) return <View style={styles.center}><Text style={styles.error}>Error loading job.</Text></View>;

  return (
    <SafeAreaView style={styles.container}>
      <ScrollView contentContainerStyle={styles.scroll}>
        <Text style={styles.title}>{job.title}</Text>
        <Text style={styles.subtitle}>Client ID: {job.client_id}</Text>
        <Text style={styles.subtitle}>📍 {job.location || 'No location provided'}</Text>
        
        <View style={styles.statusBox}>
          <Text style={styles.statusText}>Status: {job.status}</Text>
        </View>

        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Safety Checklist</Text>
          {job.checklists ? (
            job.checklists.map((item: string, i: number) => (
              <Text key={i} style={styles.checklistItem}>✅ {item}</Text>
            ))
          ) : (
            <Text style={styles.textMuted}>No checklist completed yet.</Text>
          )}
        </View>

        <View style={styles.actions}>
          <TouchableOpacity 
            style={[styles.btn, styles.btnOutline]} 
            onPress={handlePickImage}
            disabled={uploadPhoto.isPending}
          >
            <Text style={styles.btnOutlineText}>{uploadPhoto.isPending ? 'Uploading...' : 'Take Site Photo'}</Text>
          </TouchableOpacity>
          
          {job.status !== 'completed' && (
            <TouchableOpacity 
              style={styles.btn} 
              onPress={handleCompleteChecklist}
              disabled={updateJob.isPending}
            >
              <Text style={styles.btnText}>{updateJob.isPending ? 'Saving...' : 'Complete Job & Checklist'}</Text>
            </TouchableOpacity>
          )}
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#0b0f19' },
  center: { flex: 1, justifyContent: 'center', alignItems: 'center', backgroundColor: '#0b0f19' },
  error: { color: 'red' },
  scroll: { padding: 24, gap: 16 },
  title: { fontSize: 28, fontWeight: 'bold', color: 'white' },
  subtitle: { fontSize: 14, color: '#9ca3af', marginTop: 4 },
  statusBox: { padding: 12, backgroundColor: '#161b26', borderRadius: 8, borderWidth: 1, borderColor: '#1f2937' },
  statusText: { color: '#10b981', fontWeight: 'bold', textTransform: 'uppercase' },
  section: { marginTop: 24, padding: 16, backgroundColor: '#161b26', borderRadius: 12, borderWidth: 1, borderColor: '#1f2937' },
  sectionTitle: { fontSize: 18, fontWeight: 'bold', color: 'white', marginBottom: 12 },
  checklistItem: { color: '#d1d5db', marginBottom: 8, fontSize: 16 },
  textMuted: { color: '#6b7280', fontStyle: 'italic' },
  actions: { marginTop: 32, gap: 12 },
  btn: { padding: 16, backgroundColor: '#10b981', borderRadius: 12, alignItems: 'center' },
  btnText: { color: 'black', fontWeight: 'bold', fontSize: 16 },
  btnOutline: { backgroundColor: 'transparent', borderWidth: 1, borderColor: '#10b981' },
  btnOutlineText: { color: '#10b981', fontWeight: 'bold', fontSize: 16 }
});
