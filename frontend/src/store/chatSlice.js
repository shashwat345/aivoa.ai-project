import { createSlice, createAsyncThunk } from "@reduxjs/toolkit";
import { sendChatMessage } from "../api/client";

export const sendMessage = createAsyncThunk(
  "chat/send",
  async ({ message, hcpId, interactionId }, { rejectWithValue }) => {
    try {
      return await sendChatMessage({ message, hcp_id: hcpId, interaction_id: interactionId });
    } catch (err) {
      // Surface the FastAPI error detail (e.g. "Agent error: ...") instead of a generic
      // "Request failed with status code 500" message.
      const detail = err.response?.data?.detail || err.message;
      return rejectWithValue(detail);
    }
  }
);

const chatSlice = createSlice({
  name: "chat",
  initialState: {
    messages: [
      {
        role: "assistant",
        text: 'Log interaction details here (e.g., "Met Dr. Smith, discussed Product X efficacy, positive sentiment, shared brochure") or ask for help.',
      },
    ],
    status: "idle",
  },
  reducers: {
    addUserMessage(state, action) {
      state.messages.push({ role: "user", text: action.payload });
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(sendMessage.pending, (state) => {
        state.status = "loading";
      })
      .addCase(sendMessage.fulfilled, (state, action) => {
        state.status = "succeeded";
        state.messages.push({
          role: "assistant",
          text: action.payload.reply,
          toolCalled: action.payload.tool_called,
        });
      })
      .addCase(sendMessage.rejected, (state, action) => {
        state.status = "failed";
        state.messages.push({ role: "assistant", text: `Error: ${action.payload || action.error.message}` });
      });
  },
});

export const { addUserMessage } = chatSlice.actions;
export default chatSlice.reducer;
