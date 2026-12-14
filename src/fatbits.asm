.include "build/resident-equates.inc"
.org $8000
fb_module_entry:
    lda ui_visible
    sta fb_saved_ui
    lda tool
    sta fb_saved_tool
    lda ui_custom_selected
    sta fb_saved_custom
    lda ui_dotted
    sta fb_saved_dotted
    lda pen_radius
    sta fb_saved_radius
    lda ui_builtin_shape
    sta fb_saved_builtin
    lda eraser
    sta fb_saved_eraser
    lda #0
    sta tool
    sta ui_custom_selected
    sta ui_dotted
    sta pen_radius
    sta eraser
    lda fb_saved_custom
    beq fb_entry_pixel
    lda brush_valid
    beq fb_entry_pixel
    lda #1
    sta ui_custom_selected
    sta tool
fb_entry_pixel:
    lda #<fb_gradient_point
    sta fb_gradient_vector
    lda #>fb_gradient_point
    sta fb_gradient_vector+1
    lda #<fb_dot
    sta fb_dot_vector
    lda #>fb_dot
    sta fb_dot_vector+1
    lda #<fb_span
    sta fb_span_vector
    lda #>fb_span
    sta fb_span_vector+1
    lda #1
    sta ui_builtin_shape
    lda #1
    sta fb_active
    sta layer_composite_reu
    lda #0
    sta fb_busy
    sta fb_exit_requested
    sta fb_claim_source
    sta fb_claim_dest
    sta fb_handoff
    sta fb_path_active
    sta fb_stroke
    sta fb_fallback
    sta fb_shape_active
    sta fb_phase
    sta fb_hover_active
    sta fb_render_pending
    lda #1
    sta fb_block_buttons
    lda #255
    sta fb_key_old
    jsr worker_stop
    lda #11
    ldx #$26
    ldy #6
    jsr vram_claim
    bcc wide_fatbits_5
    jmp fb_open_failed
wide_fatbits_5:
    inc fb_claim_source
    lda #12
    ldx #$2c
    ldy #38
    jsr vram_claim
    bcc wide_fatbits_6
    jmp fb_open_failed
wide_fatbits_6:
    inc fb_claim_dest
    lda #$20
    sta $d03f
    lda $d03b
    ; worker_stop leaves the control register selected; select it explicitly.
    lda #$22
    sta $d039
    lda $d03b
    and #1
    sta fb_coprocessor
    lda #0
    sta $d03f
    jsr fb_limit
    lda fb_initialized
    bne fb_have_origin
    inc fb_initialized
    lda #160
    sta fb_doc_x
    lda #0
    sta fb_doc_x+1
    lda #100
    sta fb_doc_y
    lda pointer_y
    cmp #14
    bcc fb_initial_center
    cmp #182
    bcs fb_initial_center
    lda pointer_x+1
    beq fb_initial_x_low
    lda pointer_x
    cmp #18
    bcs fb_initial_center
    bcc fb_initial_pointer
fb_initial_x_low:
    lda pointer_x
    cmp #4
    bcc fb_initial_center
fb_initial_pointer:
    lda pointer_x
    sta fb_doc_x
    lda pointer_x+1
    sta fb_doc_x+1
    lda pointer_y
    sta fb_doc_y
fb_initial_center:
    jsr fb_center_doc
fb_have_origin:
    lda fb_saved_ui
    bne fb_toolbar_ready
    lda #1
    sta ui_visible
    jsr render_ui
fb_toolbar_ready:
    jsr fb_limit
    jsr fb_panel
    jsr fb_render_start
    lda #$1b
    sta $d011
fb_loop:
    jsr frame_wait
    jsr cycle_tick
    jsr input
    jsr cursor
    jsr fb_keyboard
    lda fb_exit_requested
    bne fb_exit
    jsr fb_worker_poll
    jsr fb_hover_update
    jsr fb_mouse
    lda fb_exit_requested
    bne fb_exit
    lda fb_render_pending
    beq fb_loop
    lda #0
    sta fb_render_pending
    jsr fb_render_start
    jmp fb_loop
fb_exit:
    jsr fb_hover_hide
    lda #255
    sta old_key
    lda fb_saved_ui
    sta ui_visible
    lda fb_saved_tool
    sta tool
    lda fb_saved_custom
    sta ui_custom_selected
    lda fb_saved_dotted
    sta ui_dotted
    lda fb_saved_radius
    sta pen_radius
    lda fb_saved_builtin
    sta ui_builtin_shape
    lda fb_saved_eraser
    sta eraser
    jsr worker_stop
    lda #0
    sta fb_busy
    lda fb_claim_source
    beq fb_no_source_lease
    lda #11
    jsr vram_free
fb_no_source_lease:
    lda fb_claim_dest
    beq fb_no_dest_lease
    lda #12
    jsr vram_free
fb_no_dest_lease:
    lda #0
    sta last_buttons
    sta stroke
    sta preview_active
    sta brush_preview_active
    lda fb_handoff
    eor #1
    sta input_lock
    jmp fatbits_close
fb_open_failed:
    jmp fb_exit
fb_request_render:
    jsr fb_hover_hide
    jsr fb_cancel_shape
    jsr worker_stop
    lda #0
    sta fb_busy
    sta fb_view_ready
    sta fb_stroke
    sta fb_path_active
    lda #1
    sta fb_render_pending
    sta fb_block_buttons
    jmp fb_limit
fb_limit:
    lda fb_scale
    cmp #4
    beq fb_scale_valid
    cmp #8
    beq fb_scale_valid
    lda #4
    sta fb_scale
fb_scale_valid:
    lda fb_grid
    and #1
    sta fb_grid
    lda #32
    ldx fb_scale
    cpx #4
    beq fb_limit_width
    lda #16
fb_limit_width:
    sta fb_source_width
    lda #38
    cpx #4
    beq fb_limit_height
    lda #19
fb_limit_height:
    sta fb_source_height
    lda #64
    sec
    sbc fb_source_width
    sta fb_max_x
    lda fb_origin_x+1
    cmp #1
    bcc fb_limit_y
    bne fb_clamp_x
    lda fb_origin_x
    cmp fb_max_x
    bcc fb_limit_y
fb_clamp_x:
    lda #1
    sta fb_origin_x+1
    lda fb_max_x
    sta fb_origin_x
fb_limit_y:
    lda #200
    sec
    sbc fb_source_height
    sta fb_max_y
    cmp fb_origin_y
    bcs fb_limit_ref
    sta fb_origin_y
fb_limit_ref:
    lda fb_origin_x
    sec
    sbc #48
    sta fb_ref_x
    lda fb_origin_x+1
    sbc #0
    bmi fb_ref_x_zero
    bne fb_ref_x_max
    lda fb_ref_x
    cmp #192
    bcc fb_ref_x_even
fb_ref_x_max:
    lda #192
    bne fb_ref_x_even
fb_ref_x_zero:
    lda #0
fb_ref_x_even:
    and #$fe
    sta fb_ref_x
    lda fb_origin_y
    sec
    sbc #64
    bcc fb_ref_y_zero
    cmp #49
    bcc fb_ref_y_save
    lda #48
    bne fb_ref_y_save
fb_ref_y_zero:
    lda #0
fb_ref_y_save:
    sta fb_ref_y
    rts
; Checked object DMA with an independent canvas scratch buffer.
fb_dma:
    stx fb_dma_command
    sta fb_dma_owner
    lda fb_offset
    sta rk_object_offset
    lda fb_offset+1
    sta rk_object_offset+1
    lda #0
    sta rk_cpu
    sta rk_length+1
    lda #$41
    sta rk_cpu+1
    lda fb_length
    sta rk_length
    lda fb_dma_owner
    ldx fb_dma_command
    jmp reu_object_dma
fb_row_offset:
    ldx fb_read_y
    lda fb_read_x+1
    lsr a
    lda fb_read_x
    ror a
    clc
    adc row_lo,x
    sta fb_offset
    lda row_hi,x
    adc #0
    sta fb_offset+1
    rts
fb_read_composite:
    jsr fb_row_offset
    lda #7
    ldx #$91
    jmp fb_dma
fb_sample_doc:
    lda fb_doc_x
    sta fb_read_x
    lda fb_doc_x+1
    sta fb_read_x+1
    lda fb_doc_y
    sta fb_read_y
    lda #1
    sta fb_length
    jsr fb_read_composite
    lda $4100
    sta fb_pair
    lda fb_doc_x
    and #1
    bne fb_sample_low
    lda fb_pair
    lsr a
    lsr a
    lsr a
    lsr a
    sta fb_color
    rts
fb_sample_low:
    lda fb_pair
    and #15
    sta fb_color
    rts
.include "src/fatbits-render.inc"
.include "src/fatbits-edit.inc"
.include "src/fatbits-input.inc"
.include "src/fatbits-tools.inc"
; Module-local state remains live until the resident exit restores the canvas.
fb_saved_ui: .byte 1
fb_saved_tool: .byte 0
fb_saved_custom: .byte 0
fb_saved_dotted: .byte 0
fb_saved_radius: .byte 0
fb_saved_builtin: .byte 0
fb_saved_eraser: .byte 0
fb_exit_requested: .byte 0
fb_handoff: .byte 0
fb_claim_source: .byte 0
fb_claim_dest: .byte 0
fb_busy: .byte 0
fb_view_ready: .byte 0
fb_render_pending: .byte 0
fb_coprocessor: .byte 0
fb_fallback: .byte 0
fb_block_buttons: .byte 1
fb_key_old: .byte 0
fb_key_repeat: .byte 0
fb_key: .byte 0
fb_last_buttons: .byte 0
fb_stroke_button: .byte 0
fb_stroke: .byte 0
fb_path_active: .byte 0
fb_source_width: .byte 32
fb_source_height: .byte 38
fb_max_x: .byte 32
fb_max_y: .byte 162
fb_ref_x: .byte 0
fb_ref_y: .byte 0
fb_offset: .word 0
fb_length: .byte 1
fb_dma_owner: .byte 0
fb_dma_command: .byte 0
fb_read_x: .word 0
fb_read_y: .byte 0
fb_doc_x: .word 0
fb_doc_y: .byte 0
fb_pair: .byte 0
fb_color: .byte 0
fb_zoom_worker_image:
.incbin "build/zoom-worker.bin"
fb_zoom_worker_end:
fb_module_end:
