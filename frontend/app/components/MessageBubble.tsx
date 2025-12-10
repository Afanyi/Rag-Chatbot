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
            <div className="sources-label">📄 Sources:</div>
            <div className="sources-list">
              {message.sources.map((source, idx) => (
                <span key={idx} className="source-badge" title={`Section ${source.chunk_index}`}>
                  {source.source.replace('.md', '')}
                </span>
              ))}
            </div>
          </div>
        )}
        {shouldAskFeedback && (
          <div className="feedback-section">
            <div className="feedback-question">
              Was this answer helpful and did it answer your question?
            </div>
            <div className="reactions">
              <button
                className="reaction-btn reaction-positive"
                onClick={() => handleReaction('yes')}
                title="Answer was helpful"
              >
                👍 Yes
              </button>
              <button
                className="reaction-btn reaction-negative"
                onClick={() => handleReaction('no')}
                title="Answer was not helpful"
              >
                👎 No
              </button>
            </div>
          </div>
        )}
        <div className="meta">{format(message.timestamp)}</div>
      </div>
    </div>
  );
}
