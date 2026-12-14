; Page-granular ownership. Owner 0=free, 1=display, 2=packed brush,
; 3=worker system pages, 4=input, 5=output, 6=no-REU undo,
; 7=flood visited bitmap, 8=flood seed ring.
vram_owners = $c000
vram_init:
    lda #0
    tax
vram_clear_owners:
    sta vram_owners,x
    inx
    bne vram_clear_owners
    sta canvas_base
    lda #$fa
    sta brush_vram_base
    lda reu_present
    beq vram_choose_canvas
    lda #$7a
    sta brush_vram_base
    lda #$80
    sta canvas_base
vram_choose_canvas:
    ldx canvas_base
    ldy #125
    lda #1
    jsr vram_claim
    ldx brush_vram_base
    ldy #6
    lda #2
    jsr vram_claim
    lda reu_present
    beq vram_reserve_undo
    jsr vram_reserve_worker
    jmp vram_initialized
vram_reserve_undo:
    ldx #$7d
    ldy #125
    lda #6
    jsr vram_claim
vram_initialized:
    ldx #6
    ldy #32
    lda #10
    jsr vram_claim
    lda #1
    sta vram_initialized_flag
    rts
vram_ensure:
    lda vram_initialized_flag
    bne vram_ensure_done
    jmp vram_init
vram_ensure_done:
    rts
vram_reserve_worker:
    lda #3
    ldx #0
    ldy #6
    jmp vram_claim
; Claim is all-or-nothing. A=owner, X=first page, Y=count. C=1 failure.
vram_claim:
    jsr vram_guard
    bcs vram_failed
    sta vram_request_owner
    stx vram_request_start
    sty vram_request_count
    cpy #0
    beq vram_failed
    cmp #0
    beq vram_failed
    txa
    clc
    adc vram_request_count
    bcc vram_claim_bounds_ok
    bne vram_failed
vram_claim_bounds_ok:
    lda vram_owners,x
    bne vram_failed
    inx
    dey
    bne vram_claim_bounds_ok
    ldx vram_request_start
    ldy vram_request_count
    lda vram_request_owner
vram_claim_commit:
    sta vram_owners,x
    inx
    dey
    bne vram_claim_commit
    lda vram_request_start
    clc
    rts
vram_failed:
    sec
    rts
; Allocate Y contiguous pages for owner A. Return first page in A, C=0.
vram_alloc:
    jsr vram_guard
    bcs vram_failed
    sta vram_request_owner
    sty vram_request_count
    cpy #0
    beq vram_failed
    cmp #0
    beq vram_failed
    ldx #0
    ldy #0
vram_scan:
    lda vram_owners,x
    bne vram_scan_used
    cpy #0
    bne vram_scan_run
    stx vram_request_start
vram_scan_run:
    iny
    cpy vram_request_count
    beq vram_scan_found
    jmp vram_scan_next
vram_scan_used:
    ldy #0
vram_scan_next:
    inx
    bne vram_scan
    sec
    rts
vram_scan_found:
    ldx vram_request_start
    lda vram_request_owner
    jmp vram_claim
vram_free:
    jsr vram_guard
    bcs vram_failed
    cmp #0
    beq vram_failed
    sta vram_request_owner
    ldx #0
vram_free_next:
    lda vram_owners,x
    cmp vram_request_owner
    bne vram_free_skip
    lda #0
    sta vram_owners,x
vram_free_skip:
    inx
    bne vram_free_next
    clc
    rts

vram_guard:
    pha
    lda worker_busy
    ora geometry_active
    beq vram_guard_idle
    pla
    sec
    rts
vram_guard_idle:
    pla
    clc
    rts

; Verify an existing reservation without modifying it.
vram_owned:
    sta vram_request_owner
    sty vram_request_count
    cpy #0
    beq vram_owned_failed
    txa
    clc
    adc vram_request_count
    bcc vram_owned_next
    bne vram_owned_failed
vram_owned_next:
    lda vram_owners,x
    cmp vram_request_owner
    bne vram_owned_failed
    inx
    dey
    bne vram_owned_next
    clc
    rts

vram_owned_failed:
    sec
    rts

set_graphics:
    lda #$50
    sta $d037
    lda canvas_base
    beq set_graphics_bank
    lda #1
set_graphics_bank:
    sta $d038
    rts

; Unsigned hardware math: math_a * math_b or math_a / math_b -> math_result.
; Division's fixed settling interval exceeds the FPGA divider's latency.
math_mul:
    lda #0
    beq math_start
math_div:
    lda math_b
    ora math_b+1
    bne math_div_nonzero
    sec
    rts
math_div_nonzero:
    lda #1
math_start:
    pha
    lda math_a+1
    sta $d02f
    lda math_a
    sta $d030
    lda math_b+1
    sta $d031
    lda math_b
    sta $d032
    pla
    sta $d033
    ldx #12
math_settle:
    dex
    bne math_settle
    lda $d032
    sta math_result
    lda $d031
    sta math_result+1
    clc
    rts
