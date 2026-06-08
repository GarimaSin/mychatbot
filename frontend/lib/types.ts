export type CitationSource = {
  chunk_id: string;
  document_id: string;
  title: string;
  chunk_index: number;
  content_preview: string;
  score: number;
};

export type ChatResponse = {
  session_id: string;
  message_id: string;
  answer: string;
  confidence: number;
  needs_handoff: boolean;
  sources: CitationSource[];
};

export type DocumentItem = {
  id: string;
  title: string;
  file_name?: string | null;
  mime_type?: string | null;
  status: string;
  error?: string | null;
  chunk_count: number;
  created_at: string;
  updated_at: string;
};
