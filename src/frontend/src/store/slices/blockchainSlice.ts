import { createSlice } from '@reduxjs/toolkit';

const blockchainSlice = createSlice({
  name: 'blockchain',
  initialState: {
    status: null,
    loading: false,
    error: null,
  },
  reducers: {},
});

export default blockchainSlice.reducer;