import { useDispatch, useSelector } from "react-redux";
import { updateField, submitInteraction, resetForm } from "../store/interactionSlice";
import { listHcps, createHcp } from "../api/client";
import { useState } from "react";

const INTERACTION_TYPES = ["Meeting", "Call", "Email", "Conference", "Virtual Meeting"];

export default function LogInteractionForm() {
  const dispatch = useDispatch();
  const form = useSelector((s) => s.interaction.form);
  const status = useSelector((s) => s.interaction.status);
  const [hcpId, setHcpId] = useState(null);
  const [hcpSuggestions, setHcpSuggestions] = useState([]);

  const set = (field) => (e) => dispatch(updateField({ field, value: e.target.value }));

  const onHcpNameChange = async (e) => {
    dispatch(updateField({ field: "hcpName", value: e.target.value }));
    if (e.target.value.length > 1) {
      try {
        const results = await listHcps(e.target.value);
        setHcpSuggestions(results);
      } catch {
        setHcpSuggestions([]);
      }
    }
  };

  const pickHcp = (hcp) => {
    setHcpId(hcp.id);
    dispatch(updateField({ field: "hcpName", value: hcp.name }));
    setHcpSuggestions([]);
  };

  const handleSubmit = async () => {
    let id = hcpId;
    if (!id && form.hcpName) {
      const created = await createHcp({ name: form.hcpName });
      id = created.id;
      setHcpId(id);
    }
    if (!id) return alert("Please enter an HCP name");
    await dispatch(submitInteraction({ hcpId: id, form }));
    alert("Interaction logged!");
  };

  return (
    <div className="panel">
      <h2>Interaction Details</h2>

      <div className="field-row">
        <div className="field" style={{ position: "relative" }}>
          <label>HCP Name</label>
          <input placeholder="Search or select HCP..." value={form.hcpName} onChange={onHcpNameChange} />
          {hcpSuggestions.length > 0 && (
            <div className="panel" style={{ position: "absolute", zIndex: 10, padding: 8, width: "100%" }}>
              {hcpSuggestions.map((h) => (
                <div key={h.id} style={{ padding: 6, cursor: "pointer", fontSize: 13 }} onClick={() => pickHcp(h)}>
                  {h.name} {h.specialty ? `- ${h.specialty}` : ""}
                </div>
              ))}
            </div>
          )}
        </div>
        <div className="field">
          <label>Interaction Type</label>
          <select value={form.interactionType} onChange={set("interactionType")}>
            {INTERACTION_TYPES.map((t) => (
              <option key={t} value={t}>{t}</option>
            ))}
          </select>
        </div>
      </div>

      <div className="field-row">
        <div className="field">
          <label>Date</label>
          <input type="date" value={form.date} onChange={set("date")} />
        </div>
        <div className="field">
          <label>Time</label>
          <input type="time" value={form.time} onChange={set("time")} />
        </div>
      </div>

      <div className="field">
        <label>Attendees</label>
        <input
          placeholder="Enter names or search..."
          value={form.attendees.join(", ")}
          onChange={(e) =>
            dispatch(updateField({ field: "attendees", value: e.target.value.split(",").map((s) => s.trim()) }))
          }
        />
      </div>

      <div className="field">
        <label>Topics Discussed</label>
        <textarea placeholder="Enter key discussion points..." value={form.topicsDiscussed} onChange={set("topicsDiscussed")} />
      </div>

      <div className="field">
        <label>Materials Shared</label>
        <input
          placeholder="No materials added"
          value={form.materialsShared.join(", ")}
          onChange={(e) =>
            dispatch(updateField({ field: "materialsShared", value: e.target.value.split(",").map((s) => s.trim()).filter(Boolean) }))
          }
        />
      </div>

      <div className="field">
        <label>Samples Distributed</label>
        <input
          placeholder="No samples added"
          value={form.samplesDistributed.join(", ")}
          onChange={(e) =>
            dispatch(updateField({ field: "samplesDistributed", value: e.target.value.split(",").map((s) => s.trim()).filter(Boolean) }))
          }
        />
      </div>

      <div className="field">
        <label>Observed/Inferred HCP Sentiment</label>
        <div className="sentiment-row">
          {["positive", "neutral", "negative"].map((s) => (
            <label key={s} className="sentiment-option">
              <input type="radio" name="sentiment" checked={form.sentiment === s} onChange={() => dispatch(updateField({ field: "sentiment", value: s }))} />
              {s.charAt(0).toUpperCase() + s.slice(1)}
            </label>
          ))}
        </div>
      </div>

      <div className="field">
        <label>Outcomes</label>
        <textarea placeholder="Key outcomes or agreements..." value={form.outcomes} onChange={set("outcomes")} />
      </div>

      <div className="field">
        <label>Follow-up Actions</label>
        <textarea placeholder="Enter next steps or tasks..." value={form.followUpActions} onChange={set("followUpActions")} />
      </div>

      {form.aiSuggestedFollowups.length > 0 && (
        <div className="suggestions-box">
          <div style={{ fontWeight: 600 }}>AI Suggested Follow-ups:</div>
          {form.aiSuggestedFollowups.map((s, i) => (
            <div
              key={i}
              className="suggestion-item"
              onClick={() =>
                dispatch(updateField({ field: "followUpActions", value: `${form.followUpActions}\n${s}`.trim() }))
              }
            >
              + {s}
            </div>
          ))}
        </div>
      )}

      <div style={{ marginTop: 16, display: "flex", gap: 8 }}>
        <button className="btn btn-primary" onClick={handleSubmit} disabled={status === "loading"}>
          {status === "loading" ? "Saving..." : "Save Interaction"}
        </button>
        <button className="btn btn-secondary" onClick={() => dispatch(resetForm())}>
          Reset
        </button>
      </div>
    </div>
  );
}
