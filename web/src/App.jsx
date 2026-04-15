import { useState, useCallback } from 'react';
import { AnimatePresence } from 'framer-motion';
import InputSection from './components/InputSection';
import StatsBar from './components/StatsBar';
import Panels from './components/Panels';

const API = 'http://localhost:8000/api';

const SAMPLE_TEXT = `You are an expert software architect and senior full-stack developer with 15 years of experience in building scalable distributed systems. You have deep expertise in microservices architecture, event-driven design patterns, cloud-native applications, and modern DevOps practices. You are also well-versed in database optimization, caching strategies, and real-time data processing pipelines. Your communication style should be precise, technical, and actionable.

Context: I am the lead developer of a healthcare SaaS platform called MedTrack that manages patient records, appointment scheduling, lab results, and prescription management for over 200 clinics across the United States. Our current architecture is a monolithic Django application with a PostgreSQL database, Redis for caching, and Celery for background task processing. We serve approximately 50,000 daily active users and process around 2 million API requests per day. The application is deployed on AWS using EC2 instances behind an Application Load Balancer, with RDS for the database and ElastiCache for Redis.

The system has been growing rapidly and we are experiencing several critical performance issues that need to be addressed urgently. First, our database queries are becoming increasingly slow, particularly the patient search functionality which involves full-text search across multiple tables including patient demographics, medical history, insurance information, and provider notes. The average query time has increased from 200ms to over 3 seconds in the past six months. We have already added database indexes on the most commonly queried columns, but the improvement has been minimal.

Second, our appointment scheduling system is experiencing race conditions when multiple staff members try to book the same time slot simultaneously. We implemented optimistic locking using version numbers, but this has led to a poor user experience because users frequently see "conflict" errors and have to retry their bookings. The scheduling system needs to handle complex rules including provider availability, room assignments, equipment requirements, insurance pre-authorization checks, and patient preference matching.

Third, our lab results integration is a major bottleneck. We receive HL7 FHIR messages from over 30 different laboratory systems, each with slightly different data formats and validation rules. The current integration layer processes these messages synchronously, which means a single slow laboratory connection can block the entire pipeline. We need to redesign this to handle at least 10,000 lab results per hour during peak times, with proper error handling, retry logic, and dead letter queue processing. The lab results must be matched to the correct patient records with 99.99% accuracy.

Fourth, we need to implement a real-time notification system that alerts providers when critical lab results arrive, when prescription interactions are detected, or when patient vitals fall outside normal ranges. The notification system must support multiple channels including in-app notifications, SMS via Twilio, email, and push notifications to mobile devices. Notifications must be delivered within 30 seconds of the triggering event and must include proper escalation paths if the primary provider does not acknowledge within 5 minutes.

Fifth, we are planning to add a telemedicine feature that includes video consultations, screen sharing for reviewing lab results together with patients, and real-time collaborative note-taking. This needs to integrate with our existing EHR system and must comply with HIPAA regulations for data transmission and storage. We expect up to 500 concurrent video sessions during peak hours.

Sixth, our reporting and analytics module is completely inadequate. Clinic administrators need real-time dashboards showing patient flow, revenue metrics, provider utilization rates, appointment no-show predictions, and population health trends. The current approach of running complex aggregate queries against the production database is causing performance degradation for all users. We need a proper analytics architecture that can handle both real-time and historical data analysis without impacting the transactional workload.

Seventh, we need to implement a comprehensive audit logging system that tracks every access to patient health information, as required by HIPAA. The current logging approach writes to the application log files, which is insufficient for compliance purposes. We need structured audit logs that capture who accessed what data, when, from where, and why, with tamper-evident storage and the ability to generate compliance reports on demand.

Background information that may or may not be relevant: Our development team consists of 12 developers, 3 QA engineers, and 2 DevOps engineers. We use GitHub for version control, Jenkins for CI/CD, and Jira for project management. Our monthly AWS bill is approximately $45,000. We have a 99.9% uptime SLA with our clinic customers. The legal team has emphasized that any architectural changes must maintain HIPAA compliance throughout the migration process. Our CTO prefers to use AWS-native services where possible to reduce operational overhead. The mobile app is built with React Native. We recently hired a data engineer who has experience with Apache Kafka and Spark.

Additional context about our current pain points: The monolithic architecture makes it difficult to deploy changes to one part of the system without risking regressions in other parts. Our deployment process takes about 45 minutes and requires a maintenance window. We want to move towards continuous deployment with zero-downtime releases. The test suite takes 2 hours to run completely, which slows down our development velocity significantly.

I also want to mention that we tried migrating to microservices about 18 months ago but abandoned the effort after 4 months because the team lacked experience with distributed systems and we underestimated the complexity of managing inter-service communication, distributed transactions, and data consistency. We learned a lot from that failed attempt and want to take a more incremental approach this time.

One more thing - our biggest client, a hospital network with 50 locations, is threatening to switch to a competitor unless we can demonstrate significant performance improvements within the next 90 days. They specifically complained about the slow patient search, the scheduling conflicts, and the delayed lab result notifications.

Please help me create a comprehensive migration plan that addresses all seven issues listed above. For each issue, I need you to recommend specific technologies, provide architecture diagrams described in text, estimate the implementation timeline, identify potential risks, and suggest mitigation strategies. Please prioritize the recommendations based on the business impact and implementation complexity. Also consider the team's current skill set and suggest a training plan if new technologies are required.`;

export default function App() {
  const [text, setText] = useState('');
  const [model, setModel] = useState('gpt-4');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [activeIdx, setActiveIdx] = useState(null);

  const analyze = useCallback(async () => {
    if (!text.trim()) return;
    setLoading(true);
    setResult(null);
    setActiveIdx(null);

    try {
      const res = await fetch(`${API}/analyze`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text, model }),
      });
      const data = await res.json();
      await new Promise(r => setTimeout(r, 800));
      setResult(data);
    } catch {
      alert('Backend connection failed. Make sure the server is running on port 8000.');
    } finally {
      setLoading(false);
    }
  }, [text, model]);

  const loadSample = () => setText(SAMPLE_TEXT);

  return (
    <>
      <header className="header">
        <h1>MemoryLens</h1>
        <span>LLM Context Compression Visualizer</span>
      </header>

      <InputSection
        text={text}
        setText={setText}
        model={model}
        setModel={setModel}
        onAnalyze={analyze}
        onSample={loadSample}
        loading={loading}
        tokenCount={result?.total_tokens}
      />

      <AnimatePresence>
        {result && <StatsBar result={result} />}
      </AnimatePresence>

      <Panels
        result={result}
        loading={loading}
        activeIdx={activeIdx}
        setActiveIdx={setActiveIdx}
      />
    </>
  );
}
