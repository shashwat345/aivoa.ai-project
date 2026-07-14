import { useState, useRef, useEffect } from "react";
import { useDispatch, useSelector } from "react-redux";
import { addUserMessage, sendMessage } from "../store/chatSlice";
import { addSuggestedFollowups, hydrateFromInteraction } from "../store/interactionSlice";

export default function ChatAssistant() {
  const dispatch = useDispatch();
  const messages = useSelector((s) => s.chat.messages);
  const status = useSelector((s) => s.chat.status);
  const [text, setText] = useState("");
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const send = async () => {
    if (!text.trim()) return;
    dispatch(addUserMessage(text));
    const message = text;
    setText("");
    const result = await dispatch(sendMessage({ message })).unwrap().catch((e) => null);
    if (result) {
      if (result.suggested_followups?.length) {
        dispatch(addSuggestedFollowups(result.suggested_followups));
      }
      if (result.interaction) {
        dispatch(hydrateFromInteraction(result.interaction));
      }
    }
  };

  return (
    <div className="panel chat-panel">
      <div className="chat-header">AI Assistant</div>
      <div className="chat-subheader">Log interaction via chat</div>

      <div className="chat-messages">
        {messages.map((m, i) => (
          <div key={i} className={`chat-bubble ${m.role}`}>
            {m.text}
            {m.toolCalled && (
              <div style={{ marginTop: 4, fontSize: 10, opacity: 0.6 }}>tool: {m.toolCalled}</div>
            )}
          </div>
        ))}
        {status === "loading" && <div className="chat-bubble assistant">Thinking...</div>}
        <div ref={bottomRef} />
      </div>

      <div className="chat-input-row">
        <input
          placeholder="Describe interaction..."
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && send()}
        />
        <button className="btn btn-log" onClick={send}>Log</button>
      </div>
    </div>
  );
}
