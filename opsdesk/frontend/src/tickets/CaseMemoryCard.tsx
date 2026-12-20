import React, { useState, useEffect, useCallback } from 'react';
import {
  Brain,
  History,
  Sparkles,
  ArrowRight,
  Clock,
  Repeat,
} from 'lucide-react';

interface CaseMemoryMatch {
  ticket_id: string;
  ref: string;
  title: string;
  similarity_score: number;
  similarity_pct: number;
  reason: string;
  status: string;
  created_at: string;
}

interface StoryMilestone {
  timestamp: string;
  type: string;
  summary: string;
  actor: string;
}

interface StorySoFar {
  ticket_ref: string;
  milestones: StoryMilestone[];
  narrative: string;
  total_transfers: number;
  distinct_intents: string[];
}

interface CaseMemoryCardProps {
  ticketId: string;
  token: string;
  onSelectTicket?: (ticketId: string) => void;
}

export const CaseMemoryCard: React.FC<CaseMemoryCardProps> = ({
  ticketId,
  token,
  onSelectTicket,
}) => {
  const [activeTab, setActiveTab] = useState<'story' | 'memory'>('story');
  const [story, setStory] = useState<StorySoFar | null>(null);
  const [memoryMatches, setMemoryMatches] = useState<CaseMemoryMatch[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [showSources, setShowSources] = useState<boolean>(true);

  const fetchData = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);

      const [storyRes, memoryRes] = await Promise.all([
        fetch(`/api/v1/intake/tickets/${ticketId}/story`, {
          headers: { Authorization: `Bearer ${token}` },
        }),
        fetch(`/api/v1/intake/tickets/${ticketId}/case-memory`, {
          headers: { Authorization: `Bearer ${token}` },
        }),
      ]);

      if (storyRes.ok) {
        const storyData = await storyRes.json();
        setStory(storyData);
      }
      if (memoryRes.ok) {
        const memoryData = await memoryRes.json();
        setMemoryMatches(memoryData.matches || []);
      }
    } catch (err: any) {
      setError(err.message || 'Failed to load case memory and story');
    } finally {
      setLoading(false);
    }
  }, [ticketId, token]);

  useEffect(() => {
    if (ticketId) {
      fetchData();
    }
  }, [ticketId, fetchData]);

  return (
    <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
      {/* Header Tabs */}
      <div className="flex border-b border-slate-200 bg-slate-50/70 px-4 pt-3 gap-4">
        <button
          type="button"
          onClick={() => setActiveTab('story')}
          className={`flex items-center space-x-1.5 pb-2.5 text-xs font-semibold border-b-2 transition ${
            activeTab === 'story'
              ? 'border-indigo-600 text-indigo-700'
              : 'border-transparent text-slate-500 hover:text-slate-700'
          }`}
        >
          <History className="w-4 h-4" />
          <span>Story So Far (OT28)</span>
        </button>

        <button
          type="button"
          onClick={() => setActiveTab('memory')}
          className={`flex items-center space-x-1.5 pb-2.5 text-xs font-semibold border-b-2 transition ${
            activeTab === 'memory'
              ? 'border-indigo-600 text-indigo-700'
              : 'border-transparent text-slate-500 hover:text-slate-700'
          }`}
        >
          <Brain className="w-4 h-4" />
          <span>Case Memory ({memoryMatches.length})</span>
        </button>
      </div>

      <div className="p-4">
        {loading ? (
          <div className="py-6 text-center text-xs text-slate-400">Loading factual story and memory...</div>
        ) : error ? (
          <div className="py-4 text-xs text-rose-600">{error}</div>
        ) : activeTab === 'story' ? (
          /* Story So Far (Strictly DB facts, no hallucinations) */
          <div>
            {story?.narrative ? (
              <div className="space-y-3">
                <div className="p-3 bg-slate-50 rounded-lg border border-slate-200 text-xs text-slate-700 leading-relaxed font-sans">
                  <div className="flex items-center justify-between mb-1">
                    <div className="flex items-center space-x-1.5 text-indigo-700 font-bold uppercase tracking-wider text-[11px]">
                      <Sparkles className="w-3.5 h-3.5" />
                      <span>Factual Case Summary</span>
                    </div>
                    <button
                      type="button"
                      onClick={() => setShowSources((prev) => !prev)}
                      className="text-[11px] font-semibold text-indigo-600 hover:text-indigo-800 underline"
                    >
                      {showSources ? 'Hide Sources' : 'Show Sources'}
                    </button>
                  </div>
                  {story.narrative}
                </div>

                {/* Milestones timeline (DB Sources) */}
                {showSources && (
                <div className="mt-3 space-y-2">
                  <div className="text-[11px] font-bold uppercase text-slate-400 tracking-wider">
                    Milestone Ledger ({story.milestones.length})
                  </div>
                  <div className="space-y-1.5 max-h-48 overflow-y-auto pr-1">
                    {story.milestones.map((m, idx) => (
                      <div
                        key={idx}
                        className="flex items-start space-x-2 text-xs p-2 rounded-lg bg-slate-50 border border-slate-100"
                      >
                        <Clock className="w-3.5 h-3.5 text-slate-400 mt-0.5 flex-shrink-0" />
                        <div className="flex-1">
                          <div className="text-slate-700 font-medium">{m.summary}</div>
                          <div className="text-[10px] text-slate-400 mt-0.5">
                            {new Date(m.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })} • Actor: {m.actor}
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
                )}
              </div>
            ) : (
              <div className="py-4 text-center text-xs text-slate-500">
                No milestone activity logged for this ticket yet.
              </div>
            )}
          </div>
        ) : (
          /* Case Memory Matches (OT28: reworded repeats in same agency) */
          <div>
            <p className="text-xs text-slate-500 mb-3">
              OT28: Scans agency history for reworded repeat inquiries using token overlap and intent clusters.
            </p>

            {memoryMatches.length === 0 ? (
              <div className="py-6 text-center text-xs text-slate-500">
                No historical reworded duplicates found within this agency.
              </div>
            ) : (
              <div className="space-y-2">
                {memoryMatches.map((m) => (
                  <div
                    key={m.ticket_id}
                    className="p-3 rounded-lg border border-slate-200 bg-slate-50 hover:bg-slate-100/80 transition flex items-start justify-between gap-3"
                  >
                    <div>
                      <div className="flex items-center space-x-2">
                        <button
                          type="button"
                          onClick={() => onSelectTicket?.(m.ticket_id)}
                          className="font-mono text-xs font-bold text-blue-600 hover:underline"
                        >
                          {m.ref}
                        </button>
                        <span className="px-1.5 py-0.5 rounded text-[10px] font-bold bg-indigo-100 text-indigo-800">
                          {m.similarity_pct}% Match
                        </span>
                        <span className="text-[10px] text-slate-400 capitalize">({m.status})</span>
                      </div>
                      <div className="text-xs font-medium text-slate-900 mt-1">{m.title}</div>
                      <div className="text-[11px] text-slate-500 mt-0.5 flex items-center">
                        <Repeat className="w-3 h-3 mr-1 text-slate-400" />
                        {m.reason}
                      </div>
                    </div>

                    <button
                      type="button"
                      onClick={() => onSelectTicket?.(m.ticket_id)}
                      className="text-xs font-semibold text-blue-600 hover:text-blue-800 flex items-center flex-shrink-0"
                    >
                      View <ArrowRight className="w-3 h-3 ml-0.5" />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
