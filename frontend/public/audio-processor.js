// Audio Processor Worklet for real-time audio processing
// This file is used by the AudioWorklet API to process audio in a separate thread

class AudioProcessor extends AudioWorkletProcessor {
  constructor() {
    super()
    this.bufferSize = 3200 // 100ms @ 16kHz
    this.buffer = new Int16Array(this.bufferSize)
    this.bufferIndex = 0
  }

  process(inputs, outputs, parameters) {
    const input = inputs[0]
    if (input.length > 0) {
      const channelData = input[0]
      
      for (let i = 0; i < channelData.length; i++) {
        // Convert float to 16-bit PCM
        const sample = Math.max(-1, Math.min(1, channelData[i]))
        this.buffer[this.bufferIndex++] = sample < 0 ? sample * 0x8000 : sample * 0x7FFF
        
        // When buffer is full, send to main thread
        if (this.bufferIndex >= this.bufferSize) {
          this.port.postMessage({
            type: 'audio',
            data: this.buffer.slice(0, this.bufferIndex)
          })
          this.bufferIndex = 0
        }
      }
    }
    
    return true
  }
}

registerProcessor('audio-processor', AudioProcessor)
