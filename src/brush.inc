cache_ptr = $ea
work_ptr = $ec
; All brush coordinates are bounded before reading document or VRAM.
capture_brush:
    lda #0
    jsr brush_overlay
    bcs brush_capture_failed
    jsr sync_brush
    jmp choose_brush
brush_capture_failed:
    lda module_error
    beq brush_capture_limit
    rts
brush_capture_limit:
    jmp brush_limit_error
brush_cache_row:
    lda brush_row
cache_row_a:
    pha
    lsr a
    lsr a
    lsr a
    clc
    adc #$e0
    sta cache_ptr+1
    pla
    asl a
    asl a
    asl a
    asl a
    asl a
    sta cache_ptr
    rts
blit_dimensions:
    lda #15
    sta $d03f
    lda #0
    sta $d02f
    sta $d031
    lda brush_width
    sta $d030
    lda brush_height
    sta $d032
    rts
blit_capture = sync_brush
blit_stamp:
    jsr blit_dimensions
    lda brush_vram_base
    sta $d035
    lda #0
    sta $d036
    sta $d039
    sta $d03a
    sta $d03c
    lda brush_stride
    sta $d03d
    lda #32
    sta $d03b
    lda brush_mode
    cmp #2
    bne blit_matte_key
    lda #0
    beq blit_key_ready
blit_matte_key:
    lda brush_key
    asl a
    asl a
    asl a
    asl a
    ora #8
blit_key_ready:
    sta $d02f
    lda #0
    sta $d036
    lda canvas_base
    sta $d035
    lda stamp_x
    sta $d039
    lda stamp_x+1
    sta $d03a
    lda stamp_y
    sta $d03c
    lda #160
    sta $d03d
blit_execute:
    lda #64
    sta $d03b
    ldx #0
    ldy #0
blit_wait:
    lda $d03d
    beq blit_done
    dex
    bne blit_wait
    dey
    bne blit_wait
    lda #2
    sta $02f2
    sta $d020
blit_fault:
    jmp blit_fault
blit_done:
    lda #0
    sta $d03f
    ; DMA pointer bytes double as byte offsets in normal port mode.
    ; Capture leaves $d035=$fa: clear both before UI/plot accesses.
    sta $d035
    sta $d036
    rts
stamp_brush:
    lda brush_valid
    bne stamp_start
    rts
stamp_start:
    lda ink
    sta stamp_ink
    jsr brush_position
    lda #0
    sta stamp_clipped
    sta stamp_fast
    sta shadow_only
    lda brush_preview_drawing
    bne stamp_check_display
    lda shade_mode
    beq stamp_effects_fast
    jmp stamp_cpu
stamp_effects_fast:
    jsr layer_fast_stamp_allowed
    bcs stamp_cpu
stamp_check_display:
    lda stamp_y_hi
    ora stamp_x+1
    bmi stamp_cpu
    lda stamp_x
    sta px
    lda stamp_x+1
    sta px+1
    lda stamp_y
    sta py
    jsr display_inside
    bcc stamp_cpu
    jsr brush_clip_dimensions
    lda #1
    sta stamp_clipped
    lda brush_preview_drawing
    bne stamp_visible_only
    lda brush_width
    cmp stamp_saved_width
    bne stamp_document_edges
    lda brush_height
    cmp stamp_saved_height
    beq stamp_visible_only
stamp_document_edges:
    jsr brush_restore_dimensions
    jmp stamp_cpu
stamp_visible_only:
    lda #1
    sta stamp_clipped
    lda eraser
    bne stamp_cpu
    lda buttons
    and #2
    bne stamp_cpu
    lda brush_mode
    cmp #1
    beq stamp_cpu
    lda #1
    sta stamp_fast
    jsr blit_stamp
    lda brush_preview_drawing
    bne stamp_end_fast
    jsr brush_region_setup
    lda #1
    sta brush_transfer_read
    jsr brush_region_transfer
    jsr layer_cover_brush
stamp_end_fast:
    jmp stamp_end
stamp_cpu:
    lda #0
    sta brush_row
stamp_row:
    jsr brush_cache_row
    lda #0
    sta brush_col
stamp_pixel:
    ldy brush_col
    jsr cache_get
    sta ink
    cmp brush_key
    bne stamp_opaque_pixel
    lda brush_mode
    cmp #2
    bne stamp_next
stamp_opaque_pixel:
    lda eraser
    bne stamp_background
    lda buttons
    and #2
    bne stamp_background
    lda brush_mode
    cmp #1
    bne stamp_coord
    lda foreground
    sta ink
    jmp stamp_coord
stamp_background:
    lda background
    sta ink
stamp_coord:
    lda stamp_x
    clc
    adc brush_col
    sta px
    lda stamp_x+1
    adc #0
    sta px+1
    lda stamp_y
    clc
    adc brush_row
    sta py
    lda stamp_y_hi
    adc #0
    bne stamp_next
    jsr point_inside
    bcc stamp_next
    jsr plot
stamp_next:
    inc brush_col
    lda brush_col
    cmp brush_width
    bne stamp_pixel
    inc brush_row
    lda brush_row
    cmp brush_height
    bne stamp_row
    lda #0
    sta shadow_only
    lda stamp_fast
    beq stamp_end
    jsr blit_stamp
stamp_end:
    jsr brush_restore_dimensions
    lda stamp_ink
    sta ink
    rts
; Cache $e000-$e7ff uses packed stride 32; allocator chooses the packed VRAM bank.
; The worker stages validated packed results at $c800-$cdff.
flip_brush_x:
    lda #1
    bne transform_brush
flip_brush_y:
    lda #2
    bne transform_brush
rotate_brush:
    lda #3
    bne transform_brush
grow_brush:
    lda tool
    cmp #12
    bne grow_other
    jmp grow_airbrush
grow_other:
    lda tool
    cmp #1
    beq grow_custom
    lda ui_custom_selected
    bne grow_custom
    lda pen_radius
    cmp #3
    bcs size_done
    inc pen_radius
    jmp render_status
size_done:
    rts
grow_custom:
    lda #4
    bne transform_brush
shrink_brush:
    lda tool
    cmp #12
    bne shrink_other
    jmp shrink_airbrush
shrink_other:
    lda tool
    cmp #1
    beq shrink_custom
    lda ui_custom_selected
    bne shrink_custom
    lda pen_radius
    beq size_done
    dec pen_radius
    jmp render_status
shrink_custom:
    lda #5
    bne transform_brush
; Native resize API: caller supplies new_width/new_height, preserving the
; user-facing +/- sampling semantics. Generic scaling uses MUL then DIV.
resize_brush:
    lda worker_busy
    ora brush_valid
    beq resize_done
    lda worker_busy
    bne resize_done
    lda #6
    sta transform_kind
    jsr brush_preview_hide
    jmp transform_begin
resize_done:
    rts
transform_brush:
    sta transform_kind
    lda #1
    jsr brush_overlay
    bcs resize_done
    jmp transform_begin
transform_begin:
    jsr validate_brush_size
    bcc transform_capacity_valid
    jmp brush_limit_error
transform_capacity_valid:
    lda #0
    sta brush_error
    jmp worker_submit
sync_brush:
    jsr brush_handle_update
    lda #1
    sta $d03f
    lda #0
    sta $d035
    sta $d039
    sta brush_row
    lda brush_vram_base
    sta $d03a
sync_row:
    jsr brush_cache_row
    ldy #0
sync_pair:
    lda (cache_ptr),y
    sta $d03b
    iny
    cpy brush_stride
    bne sync_pair
    inc brush_row
    lda brush_row
    cmp brush_height
    bne sync_row
    lda #0
    sta $d03f
    jsr pointer_refresh
    jmp render_status
; Reject oversized selections/transforms before touching the previous brush.
validate_brush_size:
    lda #4
    jmp brush_overlay
brush_limit_error:
    lda #<pickup_limit_text
    sta ui_notice
    lda #>pickup_limit_text
    sta ui_notice+1
    lda #1
    sta brush_error
    jmp render_status
sized_dot:
    lda px
    sec
    sbc pen_radius
    sta pen_start_x
    lda px+1
    sbc #0
    sta pen_start_x+1
    lda py
    sec
    sbc pen_radius
    sta pen_start_y
    lda pen_radius
    asl a
    clc
    adc #1
    sta pen_diameter
    lda pen_radius
    bne size_diameter_ready
    inc pen_diameter
size_diameter_ready:
    lda #0
    sta pen_row
size_row:
    lda #0
    sta pen_col
size_pixel:
    jsr ui_pen_mask
    bcc size_next
    lda pen_start_x
    clc
    adc pen_col
    sta px
    lda pen_start_x+1
    adc #0
    sta px+1
    lda pen_start_y
    clc
    adc pen_row
    sta py
    jsr point_inside
    bcc size_next
    jsr plot
size_next:
    inc pen_col
    lda pen_col
    cmp pen_diameter
    bne size_pixel
    inc pen_row
    lda pen_row
    cmp pen_diameter
    bne size_row
    rts
brush_valid: .byte 0
brush_width: .byte 0
brush_height: .byte 0
brush_stride: .byte 0
brush_error: .byte 0
new_stride: .byte 0
brush_bytes: .word 0
brush_key: .byte 0
brush_row: .byte 0
brush_col: .byte 0
capture_x: .word 0
capture_y0: .byte 0
stamp_x: .word 0
stamp_y: .byte 0
stamp_ink: .byte 0
stamp_fast: .byte 0
transform_kind: .byte 0
new_width: .byte 0
new_height: .byte 0
pen_radius: .byte 0
pen_start_x: .word 0
pen_start_y: .byte 0
pen_diameter: .byte 0
pen_row: .byte 0
pen_col: .byte 0

; All rare brush operations share a bounded 1 KB REU execution window.
brush_overlay:
    sta brush_command
    jsr worker_abort_if_busy
    jsr brush_preview_hide
    lda #8
    jsr cold_ensure
    bcs brush_overlay_done
    ldy #$78
    lda #$90
    jsr reu_workspace
    lda #8
    jsr module_load
    bcs brush_overlay_restore
    jsr $cb00
    php
    ldy #$78
    lda #$91
    jsr reu_workspace
    plp
    rts
brush_overlay_restore:
    ldy #$78
    lda #$91
    jsr reu_workspace
    sec
brush_overlay_done:
    rts
brush_command: .byte 0
cold_id: .byte 0
cold_cached: .byte 0,0
module_device: .byte 8
spare_valid: .byte 0
brush_handle: .byte 0
brush_hx: .byte 0
brush_hy: .byte 0
stamp_y_hi: .byte 0
brush_store_spare:
    lda #2
    jmp brush_overlay
brush_restore_spare:
    lda #3
    jsr brush_overlay
    bcs brush_spare_done
    jsr sync_brush
    jmp choose_brush
brush_spare_done:
    rts
brush_file_save:
    lda #10
    jmp project_open
brush_file_load:
    lda #11
    jmp project_open
brush_handle_dialog:
    lda #14
    jmp project_open

; Recompute geometric handles after pickup, load, restore and worker results.
brush_handle_update:
    lda brush_width
    sec
    sbc #1
    sta brush_hx
    lda brush_height
    sec
    sbc #1
    sta brush_hy
    lda brush_handle
    cmp #1
    bne brush_handle_corner
    lsr brush_hx
    lsr brush_hy
    rts
brush_handle_corner:
    cmp #2
    beq brush_handle_x_done
    cmp #4
    beq brush_handle_x_done
    lda #0
    sta brush_hx
brush_handle_x_done:
    lda brush_handle
    cmp #3
    bcs brush_handle_done
    lda #0
    sta brush_hy
brush_handle_done:
    rts
brush_position:
    lda px
    sec
    sbc brush_hx
    sta stamp_x
    lda px+1
    sbc #0
    sta stamp_x+1
    lda py
    sec
    sbc brush_hy
    sta stamp_y
    lda #0
    sbc #0
    sta stamp_y_hi
    rts
brush_palette_valid: .byte 0
preload_tools:
    lda #7
    jsr cold_ensure
    bcs brush_spare_done
    lda #8
    jmp cold_ensure
