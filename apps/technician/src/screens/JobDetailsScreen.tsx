import React from 'react';
import { View, Text, TouchableOpacity, StyleSheet, SafeAreaView, ActivityIndicator, ScrollView, Alert, Linking } from 'react-native';
import { StackNavigationProp } from '@react-navigation/stack';
import { RouteProp } from '@react-navigation/native';
import * as ImagePicker from 'expo-image-picker';
import * as ImageManipulator from 'expo-image-manipulator';
import { RootStackParamList } from '../types';
import { useAnalyzeSite, useClient, useJobDetail, useUpdateJob, useUploadJobPhoto } from '../hooks/useJobs';
import { api, getErrorMessage } from '../api/client';
import { mergeChecklist, normalizeStatus, readChecklist, SAFETY_CHECKLIST, STATUS_LABEL } from '../utils/job';

type JobDetailsNavigationProp = StackNavigationProp<RootStackParamList, 'JobDetails'>;
type JobDetailsRouteProp = RouteProp<RootStackParamList, 'JobDetails'>;

interface Props {
  navigation: JobDetailsNavigationProp;
  route: JobDetailsRouteProp;
}

// The upload endpoint rejects images above 4096 px or 5 MB.
const MAX_PHOTO_SIDE = 2048;

export default function JobDetailsScreen({ route }: Props) {
  const { jobId } = route.params;

  const { data: job, isLoading, isError, error } = useJobDetail(jobId);
  const { data: client } = useClient(job?.client_id);
  const updateJob = useUpdateJob();
  const uploadPhoto = useUploadJobPhoto();
  const analyzeSite = useAnalyzeSite();

  if (isLoading) return <View style={styles.center}><ActivityIndicator size="large" color="#10b981" /></View>;
  if (isError || !job) {
    return <View style={styles.center}><Text style={styles.error}>{getErrorMessage(error, 'Error loading job.')}</Text></View>;
  }

  const status = normalizeStatus(job.status);
  const checklist = readChecklist(job.checklists);

  const saveJob = (update: Parameters<typeof updateJob.mutate>[0]['update'], offlineMessage: string) => {
    updateJob.mutate(
      { jobId, update },
      {
        onSuccess: (result) => {
          if (result.offline) Alert.alert('Offline', offlineMessage);
        },
        onError: (e) => Alert.alert('Could not save', getErrorMessage(e, 'The job was not updated.')),
      }
    );
  };

  const handleStartJob = () => {
    saveJob({ status: 'in_progress' }, 'The job will be marked as started when you are back online.');
  };

  const handleCompleteChecklist = () => {
    saveJob(
      {
        status: 'completed',
        checklists: mergeChecklist(job.checklists, { completed: SAFETY_CHECKLIST }),
      },
      'The job will be marked as completed when you are back online.'
    );
  };

  const handlePickImage = async () => {
    const permission = await ImagePicker.requestCameraPermissionsAsync();
    if (!permission.granted) {
      Alert.alert('Camera access needed', 'Allow camera access in Settings to take site photos.');
      return;
    }

    const result = await ImagePicker.launchCameraAsync({
      mediaTypes: ImagePicker.MediaTypeOptions.Images,
      allowsEditing: true,
      aspect: [4, 3],
      quality: 0.8,
    });
    if (result.canceled || !result.assets || result.assets.length === 0) return;

    const picked = result.assets[0];
    const resize = picked.width >= picked.height
      ? { width: Math.min(picked.width, MAX_PHOTO_SIDE) }
      : { height: Math.min(picked.height, MAX_PHOTO_SIDE) };
    const photo = await ImageManipulator.manipulateAsync(picked.uri, [{ resize }], {
      compress: 0.7,
      format: ImageManipulator.SaveFormat.JPEG,
    });

    uploadPhoto.mutate(
      { jobId, asset: { uri: photo.uri, name: `job_${jobId}_${Date.now()}.jpg`, mimeType: 'image/jpeg' } },
      {
        onSuccess: (data) => {
          if (data.offline) Alert.alert('Offline', 'Photo queued for upload when back online');
          else Alert.alert('Success', 'Photo uploaded successfully');
        },
        onError: (e) => Alert.alert('Upload failed', getErrorMessage(e, 'The photo was not uploaded.')),
      }
    );
  };

  const handleOpenPhoto = async (fileId: string) => {
    try {
      await Linking.openURL(await api.getPhotoUrl(fileId));
    } catch (e) {
      Alert.alert('Could not open photo', getErrorMessage(e, 'Try again later.'));
    }
  };

  const handleAnalyze = () => {
    analyzeSite.mutate(
      {
        text_description: [job.title, job.location].filter(Boolean).join('. '),
        location: job.location || undefined,
      },
      { onError: (e) => Alert.alert('AI analysis failed', getErrorMessage(e, 'Try again later.')) }
    );
  };

  const analysis = analyzeSite.data;
  const recommendations = analysis?.safety_recommendations ?? checklist.safetyRecommendations;
  const riskScore = analysis?.risk_score ?? checklist.riskScore;

  return (
    <SafeAreaView style={styles.container}>
      <ScrollView contentContainerStyle={styles.scroll}>
        <Text style={styles.title}>{job.title}</Text>
        <Text style={styles.subtitle}>Client: {client?.name ?? '…'}</Text>
        {client?.phone ? (
          <TouchableOpacity onPress={() => Linking.openURL(`tel:${client.phone}`)}>
            <Text style={[styles.subtitle, styles.link]}>📞 {client.phone}</Text>
          </TouchableOpacity>
        ) : null}
        <Text style={styles.subtitle}>📍 {job.location || client?.address || 'No location provided'}</Text>
        {job.scheduled_at ? (
          <Text style={styles.subtitle}>🗓 {new Date(job.scheduled_at).toLocaleString()}</Text>
        ) : null}

        <View style={styles.statusBox}>
          <Text style={styles.statusText}>Status: {STATUS_LABEL[status]}</Text>
        </View>

        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Safety Checklist</Text>
          {checklist.completed.length > 0 ? (
            checklist.completed.map((item, i) => (
              <Text key={i} style={styles.checklistItem}>✅ {item}</Text>
            ))
          ) : (
            <Text style={styles.textMuted}>No checklist completed yet.</Text>
          )}
        </View>

        <View style={styles.section}>
          <Text style={styles.sectionTitle}>AI Risk Assessment</Text>
          {riskScore != null ? (
            <Text style={styles.checklistItem}>Risk score: {riskScore.toFixed(1)} / 10</Text>
          ) : null}
          {analysis?.analysis_source === 'fallback' ? (
            <View style={styles.fallbackBox}>
              <Text style={styles.fallbackTitle}>Not an AI analysis</Text>
              <Text style={styles.fallbackText}>
                {analysis.fallback_reason === 'no_api_key'
                  ? 'The AI service is not configured.'
                  : 'The AI service did not respond.'}{' '}
                These are placeholder figures, not a reading of this site. Do not rely on them.
              </Text>
            </View>
          ) : null}
          {analysis ? (
            <>
              <Text style={styles.checklistItem}>
                Crew {analysis.estimated_crew_size} · {analysis.estimated_labor_hours} h · {analysis.removal_difficulty}
              </Text>
              {analysis.requires_human_review && analysis.analysis_source !== 'fallback' ? (
                <Text style={styles.warning}>
                  AI confidence {Math.round(analysis.confidence * 100)}%: have a manager review this assessment.
                </Text>
              ) : null}
            </>
          ) : null}
          {recommendations.map((item, i) => (
            <Text key={i} style={styles.checklistItem}>⚠️ {item}</Text>
          ))}
          {riskScore == null && recommendations.length === 0 ? (
            <Text style={styles.textMuted}>No assessment for this job yet.</Text>
          ) : null}
          <TouchableOpacity
            style={[styles.btn, styles.btnOutline, { marginTop: 12 }]}
            onPress={handleAnalyze}
            disabled={analyzeSite.isPending}
          >
            <Text style={styles.btnOutlineText}>{analyzeSite.isPending ? 'Analyzing...' : 'Run AI Risk Check'}</Text>
          </TouchableOpacity>
        </View>

        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Site Photos</Text>
          {checklist.photos.length > 0 ? (
            checklist.photos.map((photo) => (
              <TouchableOpacity key={photo.id} onPress={() => handleOpenPhoto(photo.id)}>
                <Text style={[styles.checklistItem, styles.link]}>📷 {photo.file_name}</Text>
              </TouchableOpacity>
            ))
          ) : (
            <Text style={styles.textMuted}>No photos uploaded yet.</Text>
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

          {status === 'scheduled' && (
            <TouchableOpacity
              style={[styles.btn, styles.btnOutline]}
              onPress={handleStartJob}
              disabled={updateJob.isPending}
            >
              <Text style={styles.btnOutlineText}>{updateJob.isPending ? 'Saving...' : 'Start Job'}</Text>
            </TouchableOpacity>
          )}

          {status !== 'completed' && (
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
  center: { flex: 1, justifyContent: 'center', alignItems: 'center', backgroundColor: '#0b0f19', padding: 24 },
  error: { color: 'red', textAlign: 'center' },
  scroll: { padding: 24, gap: 16 },
  title: { fontSize: 28, fontWeight: 'bold', color: 'white' },
  subtitle: { fontSize: 14, color: '#9ca3af', marginTop: 4 },
  link: { color: '#10b981' },
  statusBox: { padding: 12, backgroundColor: '#161b26', borderRadius: 8, borderWidth: 1, borderColor: '#1f2937' },
  statusText: { color: '#10b981', fontWeight: 'bold', textTransform: 'uppercase' },
  section: { marginTop: 8, padding: 16, backgroundColor: '#161b26', borderRadius: 12, borderWidth: 1, borderColor: '#1f2937' },
  sectionTitle: { fontSize: 18, fontWeight: 'bold', color: 'white', marginBottom: 12 },
  checklistItem: { color: '#d1d5db', marginBottom: 8, fontSize: 16 },
  warning: { color: '#f59e0b', marginBottom: 8, fontSize: 14 },
  fallbackBox: { padding: 12, marginBottom: 12, borderRadius: 8, borderWidth: 1, borderColor: '#ef4444', backgroundColor: 'rgba(239, 68, 68, 0.1)' },
  fallbackTitle: { color: '#f87171', fontWeight: 'bold', fontSize: 15, marginBottom: 4 },
  fallbackText: { color: '#fca5a5', fontSize: 13 },
  textMuted: { color: '#6b7280', fontStyle: 'italic' },
  actions: { marginTop: 16, gap: 12 },
  btn: { padding: 16, backgroundColor: '#10b981', borderRadius: 12, alignItems: 'center' },
  btnText: { color: 'black', fontWeight: 'bold', fontSize: 16 },
  btnOutline: { backgroundColor: 'transparent', borderWidth: 1, borderColor: '#10b981' },
  btnOutlineText: { color: '#10b981', fontWeight: 'bold', fontSize: 16 }
});
