'use client';

import { useCallback, useEffect, useState } from 'react';
import type { Message } from '../../lib/types';

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000';

function uid() {
  return Math.random().toString(36).slice(2, 10);
}

export function useChatState() {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: uid(),
      role: 'bot',
      text:
        'Hallo! Ich bin dein HR-Chatbot. Stelle mir eine Frage zu den Unternehmensrichtlinien.',
      timestamp: Date.now(),
    },
  ]);

  const [pending, setPending] = useState(false);
  const [connected, setConnected] = useState(false);

  // Simple connectivity check against /ping
  useEffect(() => {
    async function ping() {
      try {
        const res = await fetch(`${API_BASE_URL}/ping`);
        setConnected(res.ok);
      } catch {
        setConnected(false);
      }
    }
    ping();
  }, []);

  const send = useCallback(async (text: string) => {
    const id = uid();
    const now = Date.now();

    // Add user message locally
    const userMessage: Message = {
      id,
      role: 'user',
      text,
      timestamp: now,
    };
    setMessages(prev => prev.concat(userMessage));
    setPending(true);

    try {
      const res = await fetch(`${API_BASE_URL}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: text }),
      });

      if (!res.ok) {
        throw new Error(`Backend responded with status ${res.status}`);
      }

      const data: { 
        answer: string; 
        sources?: Array<{ label: string; source: string; chunk_index: number | string; distance?: number }>;
        ask_feedback?: boolean;
      } = await res.json();

      const botMessage: Message = {
        id: `${id}-answer`,
        role: 'bot',
        text: data.answer,
        timestamp: Date.now(),
        sources: data.sources || [],
        ask_feedback: data.ask_feedback || false,
      };

      setMessages(prev => prev.concat(botMessage));
      setConnected(true);
    } catch (err: unknown) {
      const errorMessage: Message = {
        id: `${id}-error`,
        role: 'bot',
        text: `Error while talking to the backend: ${
          err instanceof Error ? err.message : String(err)
        }`,
        timestamp: Date.now(),
      };
      setMessages(prev => prev.concat(errorMessage));
      setConnected(false);
    } finally {
      setPending(false);
    }
  }, []);

  // This object is what ChatPage destructures
  return { messages, send, pending, connected };
}
