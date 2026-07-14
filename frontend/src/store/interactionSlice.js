import { createSlice, createAsyncThunk } from "@reduxjs/toolkit";
import { createInteraction, updateInteraction } from "../api/client";

const initialForm = {
  hcpName: "",
  hcpId: null,
  interactionType: "Meeting",
  date: new Date().toISOString().slice(0, 10),
  time: new Date().toTimeString().slice(0, 5),
  attendees: [],
  topicsDiscussed: "",
  materialsShared: [],
  samplesDistributed: [],
  sentiment: "neutral",
  outcomes: "",
  followUpActions: "",
  aiSuggestedFollowups: [],
};

export const submitInteraction = createAsyncThunk(
  "interaction/submit",
  async ({ hcpId, form }) => {
    const payload = {
      hcp_id: hcpId,
      interaction_type: form.interactionType,
      date: form.date,
      time: form.time,
      attendees: form.attendees,
      topics_discussed: form.topicsDiscussed,
      materials_shared: form.materialsShared,
      samples_distributed: form.samplesDistributed,
      sentiment: form.sentiment,
      outcomes: form.outcomes,
      follow_up_actions: form.followUpActions,
      ai_suggested_followups: form.aiSuggestedFollowups,
      source: "form",
    };
    return await createInteraction(payload);
  }
);

export const editInteraction = createAsyncThunk(
  "interaction/edit",
  async ({ id, patch }) => await updateInteraction(id, patch)
);

const interactionSlice = createSlice({
  name: "interaction",
  initialState: {
    form: initialForm,
    lastSaved: null,
    status: "idle",
    error: null,
  },
  reducers: {
    updateField(state, action) {
      const { field, value } = action.payload;
      state.form[field] = value;
    },
    addSuggestedFollowups(state, action) {
      state.form.aiSuggestedFollowups = [
        ...new Set([...state.form.aiSuggestedFollowups, ...action.payload]),
      ];
    },
    hydrateFromInteraction(state, action) {
      const i = action.payload;
      state.form = {
        ...state.form,
        interactionType: i.interaction_type,
        date: i.date,
        time: i.time,
        attendees: i.attendees || [],
        topicsDiscussed: i.topics_discussed || "",
        materialsShared: i.materials_shared || [],
        samplesDistributed: i.samples_distributed || [],
        sentiment: i.sentiment,
        outcomes: i.outcomes || "",
        followUpActions: i.follow_up_actions || "",
        aiSuggestedFollowups: i.ai_suggested_followups || [],
      };
      state.lastSaved = i;
    },
    resetForm(state) {
      state.form = initialForm;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(submitInteraction.pending, (state) => {
        state.status = "loading";
      })
      .addCase(submitInteraction.fulfilled, (state, action) => {
        state.status = "succeeded";
        state.lastSaved = action.payload;
      })
      .addCase(submitInteraction.rejected, (state, action) => {
        state.status = "failed";
        state.error = action.error.message;
      })
      .addCase(editInteraction.fulfilled, (state, action) => {
        state.lastSaved = action.payload;
      });
  },
});

export const { updateField, addSuggestedFollowups, hydrateFromInteraction, resetForm } =
  interactionSlice.actions;
export default interactionSlice.reducer;
