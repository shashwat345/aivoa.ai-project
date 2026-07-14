import LogInteractionForm from "./components/LogInteractionForm";
import ChatAssistant from "./components/ChatAssistant";

export default function App() {
  return (
    <div className="app-shell">
      <div className="app-header">Log HCP Interaction</div>
      <div className="log-interaction-grid">
        <LogInteractionForm />
        <ChatAssistant />
      </div>
    </div>
  );
}
