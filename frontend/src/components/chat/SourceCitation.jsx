import { useState } from "react";
import { ChevronDown, ChevronRight, FileText } from "lucide-react";

// Danh sách nguồn trích dẫn của một câu trả lời: [{ n, label, snippet }]
function SourceCitation({ sources = [] }) {
    const [open, setOpen] = useState(false);

    if (sources.length === 0) return null;

    return (
        <div className="citation">
            <button type="button" className="citation-button" onClick={() => setOpen(!open)}>
                {open ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
                Nguồn trích dẫn ({sources.length})
            </button>

            {open && (
                <div className="citation-content">
                    {sources.map((source) => (
                        <div className="citation-item" key={source.n}>
                            <FileText size={14} className="flex-shrink-0 mt-1" />
                            <span>
                                <strong>[{source.n}]</strong> {source.label}
                                <small className="d-block text-secondary">{source.snippet}…</small>
                            </span>
                        </div>
                    ))}
                </div>
            )}
        </div>
    );
}

export default SourceCitation;
