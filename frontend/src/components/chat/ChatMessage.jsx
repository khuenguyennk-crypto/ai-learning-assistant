import ReactMarkdown from "react-markdown";

import SourceCitation from "./SourceCitation";

function ChatMessage({ message }) {
    const isUser = message.role === "user";

    return (
        <div className={isUser ? "message user-message" : "message ai-message"}>
            {isUser ? <p>{message.content}</p> : <ReactMarkdown>{message.content}</ReactMarkdown>}
            {!isUser && <SourceCitation sources={message.sources || []} />}
        </div>
    );
}

export default ChatMessage;
