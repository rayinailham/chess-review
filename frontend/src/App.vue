<script setup lang="ts">
import { computed, ref } from 'vue'
import { Chess } from 'chess.js'

type MoveAnalysis = {
  ply: number
  move_number: number
  color: 'white' | 'black'
  san: string
  fen_before: string
  fen_after: string
  phase: string
  label: string | null
  eval_cp: number | null
  loss_cp: number | null
  explanation: string | null
  best_lines: Array<{ eval_cp: number; pv: string[]; best_move: string | null }> | null
}

type Review = {
  id: string
  status: string
  progress: number
  pov: 'white' | 'black'
  level: string
  opening: { eco: string | null; name: string; matched_plies: number; out_of_book: boolean } | null
  summary: { accuracy: number; average_loss_cp: number; opening_principle_score: number; critical_count: number } | null
  error: string | null
  moves: MoveAnalysis[]
}

const samplePgn = `[Event "Sample"]
[White "White"]
[Black "Black"]

1. e4 e5 2. Nf3 Nc6 3. Bb5 a6 4. Ba4 Nf6 5. O-O Be7 6. Re1 b5 7. Bb3 d6`

const pgn = ref(samplePgn)
const pov = ref<'white' | 'black'>('white')
const level = ref<'beginner' | 'intermediate' | 'advanced'>('intermediate')
const reviewId = ref('')
const review = ref<Review | null>(null)
const error = ref('')
const loading = ref(false)
const selectedPly = ref(0)
const branchFen = ref('')
const branchEval = ref<any>(null)

const selectedMove = computed(() => review.value?.moves.find(move => move.ply === selectedPly.value) ?? null)
const currentFen = computed(() => branchFen.value || selectedMove.value?.fen_after || '')
const branchLines = computed(() => branchEval.value?.lines ?? [])

async function createReview() {
  error.value = ''
  loading.value = true
  review.value = null
  selectedPly.value = 0
  try {
    const response = await fetch('/api/reviews', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ pgn: pgn.value, pov: pov.value, level: level.value }),
    })
    if (!response.ok) throw new Error(JSON.stringify(await response.json()))
    const data = await response.json()
    reviewId.value = data.review_id
    pollReview()
  } catch (err) {
    error.value = String(err)
    loading.value = false
  }
}

async function pollReview() {
  if (!reviewId.value) return
    const statusResponse = await fetch(`/api/reviews/${reviewId.value}/status`)
    if (!statusResponse.ok) throw new Error(JSON.stringify(await statusResponse.json()))
    const status = await statusResponse.json()
    const reviewResponse = await fetch(`/api/reviews/${reviewId.value}`)
    if (!reviewResponse.ok) throw new Error(JSON.stringify(await reviewResponse.json()))
    review.value = await reviewResponse.json()
  if (review.value?.moves.length && selectedPly.value === 0) {
    selectedPly.value = review.value.moves[0].ply
    branchFen.value = review.value.moves[0].fen_before
  }
  if (status.status === 'completed' || status.status === 'failed') {
    loading.value = false
    return
  }
  window.setTimeout(pollReview, 1500)
}

function selectMove(move: MoveAnalysis) {
  selectedPly.value = move.ply
  branchFen.value = move.fen_after
  branchEval.value = null
}

function tryMove(uci: string) {
  if (!branchFen.value) return
  const chess = new Chess(branchFen.value)
  const move = chess.move({ from: uci.slice(0, 2), to: uci.slice(2, 4), promotion: uci[4] })
  if (move) {
    branchFen.value = chess.fen()
    branchEval.value = null
  }
}

async function analyzeBranch() {
  branchEval.value = null
  const response = await fetch('/api/eval', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ fen: branchFen.value }),
  })
  if (!response.ok) throw new Error(JSON.stringify(await response.json()))
  branchEval.value = await response.json()
}
</script>

<template>
  <main class="shell">
    <section class="hero">
      <div>
        <p class="eyebrow">Local chess review</p>
        <h1>Stockfish truth, coach words.</h1>
        <p class="sub">Paste one PGN. Pick POV. Get engine labels, opening ID, critical-move coaching, replay, branch eval.</p>
      </div>
      <div class="panel input-panel">
        <label for="pgn-input">PGN</label>
        <textarea id="pgn-input" v-model="pgn" spellcheck="false" />
        <div class="controls">
          <label>POV
            <select v-model="pov">
              <option value="white">White</option>
              <option value="black">Black</option>
            </select>
          </label>
          <label>Level
            <select v-model="level">
              <option value="beginner">Beginner</option>
              <option value="intermediate">Intermediate</option>
              <option value="advanced">Advanced</option>
            </select>
          </label>
          <button :disabled="loading" @click="createReview">{{ loading ? 'Analyzing...' : 'Review game' }}</button>
        </div>
        <p v-if="error" class="error">{{ error }}</p>
      </div>
    </section>

    <section v-if="review" class="grid">
      <aside class="panel summary">
        <p class="eyebrow">Progress {{ review.progress }}%</p>
        <h2>{{ review.opening?.eco ?? '---' }} {{ review.opening?.name ?? 'Opening pending' }}</h2>
        <div v-if="review.summary" class="stats">
          <span><b>{{ review.summary.accuracy }}</b> accuracy</span>
          <span><b>{{ review.summary.average_loss_cp }}</b> avg loss cp</span>
          <span><b>{{ review.summary.opening_principle_score }}</b> opening</span>
        </div>
        <p v-if="review.error" class="error">{{ review.error }}</p>
      </aside>

      <section class="panel board-panel">
        <div class="board-placeholder">
          <span>FEN</span>
          <code>{{ currentFen }}</code>
        </div>
        <div class="branch">
          <label class="sr-only" for="branch-move">Try UCI move</label>
          <input id="branch-move" placeholder="Try UCI move, e.g. e2e4" @keydown.enter="tryMove(($event.target as HTMLInputElement).value); ($event.target as HTMLInputElement).value = ''" />
          <button :disabled="!branchFen" @click="analyzeBranch">Analyze position</button>
        </div>
        <div v-if="branchLines.length" class="lines">
          <h3>Branch Stockfish lines</h3>
          <p v-for="line in branchLines" :key="line.pv.join('-')">
            {{ line.eval_cp }} cp · {{ line.pv.join(' ') || line.best_move }}
          </p>
        </div>
      </section>

      <section class="panel moves">
        <h2>Moves</h2>
        <button v-for="move in review.moves" :key="move.ply" :class="['move-row', move.label, { active: move.ply === selectedPly }]" @click="selectMove(move)">
          <span>{{ move.move_number }}. {{ move.color === 'white' ? move.san : '... ' + move.san }}</span>
          <small>{{ move.phase }} {{ move.label ?? '' }} {{ move.loss_cp !== null ? `${move.loss_cp}cp` : '' }}</small>
        </button>
      </section>

      <section class="panel explanation">
        <h2>Coach note</h2>
        <p v-if="selectedMove?.explanation">{{ selectedMove.explanation }}</p>
        <p v-else>Select critical move. LLM notes appear after engine pass.</p>
        <div v-if="selectedMove?.best_lines" class="lines">
          <h3>Stockfish lines</h3>
          <p v-for="line in selectedMove.best_lines" :key="line.pv.join('-')">
            {{ line.eval_cp }} cp · {{ line.pv.join(' ') }}
          </p>
        </div>
      </section>
    </section>
  </main>
</template>
