export interface User {
  id: string;
  email: string;
  role: 'Technician' | 'CrewLeader';
  tenantId: string;
}

export interface Job {
  id: string;
  title: string;
  clientName: string;
  clientPhone: string;
  location: string;
  status: 'Scheduled' | 'In Progress' | 'Completed';
  beforePhoto?: string;
  afterPhoto?: string;
  aiAssessment?: string;
  signature?: string;
}

export type RootStackParamList = {
  Login: undefined;
  Home: undefined;
  JobDetails: { jobId: string };
  AIReport: { jobId: string };
  Signature: { jobId: string };
};
