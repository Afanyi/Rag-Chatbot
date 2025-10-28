'use client';

import { useCallback, useEffect, useMemo, useState } from 'react';
import type { Message } from '../../lib/types';
import { useWsStream } from './useWsStream';
import { uid } from '../../lib/uid';

export function useChatState() {
  const [messages, setMessages] = useState<Message[]>([
    { id: uid(), role: 'bot', text: 'Hi! Ask me anything.', timestamp: Date.now() }
  ]);
  const [pending, setPending] = useState(false);

  const wsUrl = process.env.NEXT_PUBLIC_WS_URL;
  const { connected, send } = useWsStream(wsUrl);

  const sendMessage = useCallback((text: string) => {
    const userMessage: Message = { id: uid(), role: 'user', text, timestamp: Date.now() };
    setMessages(prev => [...prev, userMessage]);
    setPending(true);

    // If a websocket is configured, try sending there
    if (connected && send) {
      send(JSON.stringify({ type: 'user_message', text }));
      // For now, also append a local echo after a short delay
      setTimeout(() => {
        setMessages(prev => [
          ...prev,
          { id: uid(), role: 'bot', text: `Echo: ${text}`, timestamp: Date.now() }
        ]);
        setPending(false);
      }, 400);
      return;
    }

    // No backend yet: simulate a very small reply
    setTimeout(() => {
      setMessages(prev => [
        ...prev,
        { id: uid(), role: 'bot', text: `🤖 ${text}`, timestamp: Date.now() }
      ]);
      setPending(false);
    }, 350);
  }, [connected, send]);

  // Optional: receive messages from WS (if your backend sends them)
  useEffect(() => {
    // handled inside useWsStream via onmessage -> call setMessages there if needed
  }, []);

  return useMemo(() => ({ messages, sendMessage, pending }), [messages, sendMessage, pending]);
}
