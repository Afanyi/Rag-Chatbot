export type Role = 'user' | 'bot';

export interface Source {
  label: string;
  source: string;
  chunk_index: number | string;
  distance?: number;
}

export interface Message {
  id: string;
  role: Role;
  text: string;
  timestamp: number;
  sources?: Source[];
  ask_feedback?: boolean;  // Flag pour afficher la question de feedback après les sources
}
