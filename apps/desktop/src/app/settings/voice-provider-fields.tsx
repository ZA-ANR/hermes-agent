// Voice / TTS / STT provider settings are removed in this GenAI.mil fork.

export function voiceProviderKeys(_section: 'tts' | 'stt', _providerKey: string): string[] {
  return []
}

interface VoiceProviderFieldsProps {
  config?: Record<string, unknown>
  onSaved?: () => void
  profile?: string | null
  providerKey?: string
  section?: 'tts' | 'stt'
  [key: string]: unknown
}

export function VoiceProviderFields(_props: VoiceProviderFieldsProps) {
  return null
}
