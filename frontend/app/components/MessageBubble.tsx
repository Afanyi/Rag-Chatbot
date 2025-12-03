'use client';

import type { Message } from '../../lib/types';
import { format } from '../../lib/time';

export default function MessageBubble({ 
  message, 
  onReaction 
}: { 
  message: Message;
  onReaction?: (reaction: 'yes' | 'no') => void;
}) {
  const mine = message.role === 'user';
  const hasSources = !mine && message.sources && message.sources.length > 0;
  const shouldAskFeedback = !mine && message.ask_feedback && onReaction;

  const handleReaction = (reaction: 'yes' | 'no') => {
    if (onReaction) {
      onReaction(reaction);
    }
  };

  return (
    <div className={`row ${mine ? 'right' : 'left'}`}>
      <div className={`bubble ${mine ? 'mine' : 'theirs'}`}>
        <div className="text">{message.text}</div>
        {hasSources && message.sources && (
          <div className="sources">
            <div className="sources-label">📄 Quellen:</div>
            <div className="sources-list">
              {message.sources.map((source, idx) => (
                <span key={idx} className="source-badge" title={`Abschnitt ${source.chunk_index}`}>
                  {source.source.replace('.md', '')}
                </span>
              ))}
            </div>
          </div>
        )}
        {shouldAskFeedback && (
          <div className="feedback-section">
            <div className="feedback-question">
              War diese Antwort hilfreich und beantwortet sie deine Frage?
            </div>
            <div className="reactions">
              <button
                className="reaction-btn reaction-positive"
                onClick={() => handleReaction('yes')}
                title="Antwort war hilfreich"
              >
                👍 Ja
              </button>
              <button
                className="reaction-btn reaction-negative"
                onClick={() => handleReaction('no')}
                title="Antwort war nicht hilfreich"
              >
                👎 Nein
              </button>
            </div>
          </div>
        )}
        <div className="meta">{format(message.timestamp)}</div>
      </div>
    </div>
  );
}
