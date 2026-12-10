/**
 * WebRTC mesh for a Tavola (voice table): peer connections, mute and screen share.
 *
 * The manager owns the media and peer state; the React component subscribes to changes. The
 * server relays SDP and ICE between members (see `apps/api/.../internal/ws.py`).
 */

import { ICE_SERVERS } from "./live";

export interface VoicePeerState {
  userId: string;
  displayName: string;
  stream: MediaStream | null;
}

type Listener = () => void;

export class VoiceTable {
  private peers = new Map<string, VoicePeerState>();
  private connections = new Map<string, RTCPeerConnection>();
  private listeners = new Set<Listener>();
  private _localStream: MediaStream | null = null;
  private channelId: string | null = null;
  private meId: string;

  muted = false;
  sharing = false;
  error: string | null = null;

  constructor(meId: string) {
    this.meId = meId;
  }

  subscribe = (listener: Listener) => {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  };

  private emit() {
    for (const listener of this.listeners) listener();
  }

  snapshot(): VoicePeerState[] {
    return [...this.peers.values()];
  }

  get localStream(): MediaStream | null {
    return this._localStream;
  }

  get inTable(): boolean {
    return this.channelId !== null;
  }

  get currentChannelId(): string | null {
    return this.channelId;
  }

  send: (payload: Record<string, unknown>) => void = () => {};

  async join(channelId: string, displayName: string) {
    if (this.channelId === channelId) return;
    this.hangUp(false);
    try {
      this._localStream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch {
      this.error = "Microfono non disponibile: concede il permesso e riprova";
      this.emit();
      return;
    }
    this.error = null;
    this.muted = false;
    this.channelId = channelId;
    this.peers.set(this.meId, { userId: this.meId, displayName, stream: null });
    this.emit();
    this.send({ type: "voice_join", channel_id: channelId });
  }

  hangUp(notify = true) {
    for (const connection of this.connections.values()) connection.close();
    this.connections.clear();
    this._localStream?.getTracks().forEach((track) => track.stop());
    this._localStream = null;
    this.peers.clear();
    this.sharing = false;
    const previous = this.channelId;
    this.channelId = null;
    if (notify && previous) this.send({ type: "voice_leave", channel_id: previous });
    this.emit();
  }

  toggleMute() {
    if (!this._localStream) return;
    this.muted = !this.muted;
    for (const track of this._localStream.getAudioTracks()) track.enabled = !this.muted;
    this.emit();
  }

  async toggleShare() {
    try {
      if (this.sharing) {
        this.setSharing(false);
        return;
      }
      const screen = await navigator.mediaDevices.getDisplayMedia({ video: true });
      const track = screen.getVideoTracks()[0];
      if (!track) {
        for (const own of screen.getTracks()) own.stop();
        return;
      }
      for (const connection of this.connections.values()) {
        connection.addTrack(track, screen);
      }
      track.onended = () => this.setSharing(false);
      this.sharing = true;
      this.emit();
    } catch {
      this.error = "Condivisione schermo annullata";
      this.emit();
    }
  }

  private setSharing(next: boolean) {
    for (const connection of this.connections.values()) {
      for (const sender of connection.getSenders()) {
        if (sender.track?.kind === "video") {
          try {
            connection.removeTrack(sender);
          } catch {
            // the track may already be gone
          }
        }
      }
    }
    this.sharing = next;
    this.emit();
  }

  onRoster(participants: { user_id: string; display_name: string }[]) {
    const seen = new Set<string>();
    for (const participant of participants) {
      if (participant.user_id === this.meId) continue;
      seen.add(participant.user_id);
      if (!this.peers.has(participant.user_id)) {
        this.peers.set(participant.user_id, {
          userId: participant.user_id,
          displayName: participant.display_name,
          stream: null,
        });
      }
      if (this.channelId && this._localStream) {
        void this.call(participant.user_id);
      }
    }
    for (const userId of [...this.peers.keys()]) {
      if (userId === this.meId) continue;
      if (!seen.has(userId)) {
        this.connections.get(userId)?.close();
        this.connections.delete(userId);
        this.peers.delete(userId);
      }
    }
    this.emit();
  }

  private async call(peerId: string) {
    const connection = this.ensureConnection(peerId);
    const offer = await connection.createOffer();
    await connection.setLocalDescription(offer);
    this.send({
      type: "voice_signal",
      to: peerId,
      channel_id: this.channelId,
      data: { sdp: { type: "offer", sdp: offer.sdp } },
    });
  }

  private ensureConnection(peerId: string): RTCPeerConnection {
    let connection = this.connections.get(peerId);
    if (connection) return connection;
    connection = new RTCPeerConnection({ iceServers: ICE_SERVERS });
    this.connections.set(peerId, connection);
    if (this._localStream) {
      for (const track of this._localStream.getTracks()) {
        connection.addTrack(track, this._localStream);
      }
    }
    connection.onicecandidate = (event) => {
      if (event.candidate) {
        this.send({
          type: "voice_signal",
          to: peerId,
          channel_id: this.channelId,
          data: { candidate: event.candidate.toJSON() },
        });
      }
    };
    connection.ontrack = (event) => {
      const peer = this.peers.get(peerId);
      if (peer) {
        peer.stream = event.streams[0] ?? new MediaStream([event.track]);
        this.emit();
      }
    };
    return connection;
  }

  async handleSignal(from: string, data: { sdp?: RTCSessionDescriptionInit; candidate?: RTCIceCandidateInit }) {
    if (data.sdp) {
      const connection = this.ensureConnection(from);
      await connection.setRemoteDescription(new RTCSessionDescription(data.sdp));
      if (data.sdp.type === "offer") {
        const answer = await connection.createAnswer();
        await connection.setLocalDescription(answer);
        this.send({
          type: "voice_signal",
          to: from,
          channel_id: this.channelId,
          data: { sdp: { type: "answer", sdp: answer.sdp } },
        });
      }
    } else if (data.candidate) {
      await this.ensureConnection(from)
        .addIceCandidate(new RTCIceCandidate(data.candidate))
        .catch(() => undefined);
    }
  }
}
