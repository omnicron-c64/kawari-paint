; Geometry module executes in RAM beneath I/O with $01=$34. Only these
; callbacks make hardware accesses, restoring $34 before returning to it.
draw_circle:
    jsr geometry_enter
    bcc geometry_circle_ready
    rts
geometry_circle_ready:
    lda #$34
    sta $01
    jsr g_fill_init
    jsr circle_engine
    jsr g_fill_finish
    jmp geometry_return
draw_ellipse:
    jsr geometry_enter
    bcc geometry_ellipse_ready
    rts
geometry_ellipse_ready:
    lda #$34
    sta $01
    jsr g_fill_init
    jsr ellipse_engine
    jsr g_fill_finish
geometry_return:
    lda #$35
    sta $01
    lda geometry_pen
    sta pen_radius
    lda #0
    sta geometry_active
    rts
geometry_enter:
    lda worker_busy
    ora geometry_active
    bne geometry_reject
    lda anchor_x
    sta px
    lda anchor_x+1
    sta px+1
    lda anchor_y
    sta py
    jsr point_inside
    bcc geometry_reject
    lda end_x
    sta px
    lda end_x+1
    sta px+1
    lda end_y
    sta py
    jsr point_inside
    bcc geometry_reject
    jsr brush_preview_hide
    lda pen_radius
    sta geometry_pen
    lda #0
    sta geometry_filled
    lda tool
    cmp #9
    bcc geometry_outline
    lda preview_mode
    bne geometry_outline
    lda #1
    sta geometry_filled
    lda #0
    sta pen_radius
geometry_outline:
    lda #1
    sta geometry_active
    lda #0
    sta geometry_abort
    clc
    rts
geometry_reject:
    sec
    rts
geometry_dot:
    lda #$35
    sta $01
    jsr dot
    jmp geometry_bank_return
geometry_line:
    lda #$35
    sta $01
    lda geometry_filled
    beq geometry_plain_line
    lda gradient_mode
    beq geometry_plain_line
    jsr gradient_degenerate
    jmp geometry_bank_return
geometry_plain_line:
    jsr shape_start
    jsr line
    jmp geometry_bank_return
geometry_span:
    lda #$35
    sta $01
    jsr filled_x_ready
    jmp geometry_bank_return
geometry_mul:
    lda #$35
    sta $01
    jsr math_mul
    lda $d02f
    pha
    lda $d030
    pha
    lda $d031
    pha
    lda $d032
    pha
    lda #$34
    sta $01
    pla
    sta g_result
    pla
    sta g_result+1
    pla
    sta g_result+2
    pla
    sta g_result+3
    rts
geometry_port:
    lda #0
    sta $d03f
    sta $d035
    sta $d036
    lda g_vaddr
    sta $d039
    lda g_vaddr+1
    sta $d03a
    rts
geometry_peek:
    lda #$35
    sta $01
    jsr geometry_port
    lda $d03b
    sta g_read
    jmp geometry_bank_return
geometry_or:
    lda #$35
    sta $01
    jsr geometry_port
    lda $d03b
    ora g_mask
    sta $d03b
    jmp geometry_bank_return
geometry_queue_put:
    lda geometry_snapshot
    beq geometry_vram_put
    jmp geometry_ram_put
geometry_vram_put:
    lda #$35
    sta $01
    jsr geometry_port
    lda #1
    sta $d03f
    lda g_seed_x
    sta $d03b
    lda g_seed_x+1
    sta $d03b
    lda g_seed_y
    sta $d03b
    jmp geometry_port_done
geometry_queue_get:
    lda geometry_snapshot
    beq geometry_vram_get
    jmp geometry_ram_get
geometry_vram_get:
    lda #$35
    sta $01
    jsr geometry_port
    lda #1
    sta $d03f
    lda $d03b
    sta g_seed_x
    lda $d03b
    sta g_seed_x+1
    lda $d03b
    sta g_seed_y
geometry_port_done:
    lda #0
    sta $d03f
geometry_bank_return:
    lda #$34
    sta $01
    rts
geometry_poll:
    lda #$35
    sta $01
    lda #$ff
    sta $dc02
    lda #$7f
    sta $dc00
    lda $dc01
    and #$80
    bne geometry_no_abort
    lda #1
    sta geometry_abort
geometry_no_abort:
    lda #$40
    sta $dc00
    lda #$c0
    sta $dc02
    jsr input
    jsr layer_compose
geometry_feedback_ready:
    jsr cursor
    jmp geometry_bank_return

; Fill preparation happens with I/O visible, before the geometry lock is set.
flood_fill_ready:
    lda worker_busy
    ora geometry_active
    beq flood_host_idle
    rts
flood_host_idle:
    jsr brush_preview_hide
    jsr inside
    bcs flood_host_inside
    rts
flood_host_inside:
    jsr layer_flood_prepare
    bcc flood_nonuniform
    rts
flood_nonuniform:
    lda #0
    sta geometry_abort
    sta geometry_error
    sta geometry_lease
    sta geometry_snapshot
    lda reu_present
    bne flood_host_allocate
    lda #1
    sta geometry_snapshot
    lda #$c8
    sta geometry_queue
    jmp flood_clear_done
flood_host_allocate:
    lda #7
    ldy #32
    jsr vram_alloc
    bcs flood_host_failed
    sta geometry_bitmap
    lda #8
    ldy #32
    jsr vram_alloc
    bcs flood_host_failed
    sta geometry_queue
    ; Clear the visited bitmap with a block fill. Queue entries are overwritten.
    lda #15
    sta $d03f
    lda #0
    sta $d035
    sta $d039
    sta $d03c
    lda #32
    sta $d036
    lda geometry_bitmap
    sta $d03a
    lda #4
    sta $d03b
    ldx #0
    ldy #0
flood_clear_wait:
    lda $d035
    ora $d036
    beq flood_clear_done
    dex
    bne flood_clear_wait
    dey
    bne flood_clear_wait
    lda #0
    sta $d03f
    jmp flood_host_failed
flood_clear_done:
    lda #0
    sta $d03f
    sta brush_error
    jsr render_status
    jsr snapshot
    lda #1
    sta geometry_active
    lda geometry_lease
    sta geometry_no_display
    lda #$34
    sta $01
    jsr flood_engine
    lda #$35
    sta $01
    lda #0
    sta geometry_active
    sta geometry_no_display
    jsr flood_host_release
    lda #1
    sta input_lock
flood_host_done:
    rts
flood_host_failed:
    lda #1
    sta geometry_error
    jsr flood_host_release
    lda #2
    sta brush_error
    jmp render_status
flood_host_release:
    lda #7
    jsr vram_free
    lda #8
    jsr vram_free
    lda geometry_lease
    beq flood_release_done
    lda #1
    ldx #0
    ldy #125
    jsr vram_claim
    lda #0
    sta geometry_lease
    jsr upload
    jsr set_graphics
    lda #$1b
    sta $d011
flood_release_done:
    rts

geometry_active: .byte 0
geometry_no_display: .byte 0
geometry_lease: .byte 0
geometry_abort: .byte 0
geometry_error: .byte 0
geometry_target: .byte 0
geometry_bitmap: .byte 0
geometry_queue: .byte 0
g_seed_x: .word 0
g_seed_y: .byte 0
g_vaddr: .word 0
g_mask: .byte 0
g_read: .byte 0
; Testable capacity, with an allocated 8192-byte ring (2048 four-byte slots).
flood_queue_limit: .word 2048

; Keep the packed source stride intact while restricting DMA width/height.
brush_clip_dimensions:
    lda brush_width
    sta stamp_saved_width
    lda brush_height
    sta stamp_saved_height
    lda #64
    ldx ui_visible
    beq brush_clip_right
    lda #18
brush_clip_right:
    sec
    sbc stamp_x
    sta temp
    lda #1
    sbc stamp_x+1
    bne brush_clip_y
    lda temp
    cmp brush_width
    bcs brush_clip_y
    sta brush_width
brush_clip_y:
    lda #200
    ldx ui_visible
    beq brush_clip_bottom
    lda #182
brush_clip_bottom:
    sec
    sbc stamp_y
    cmp brush_height
    bcs brush_clip_done
    sta brush_height
brush_clip_done:
    rts
brush_restore_dimensions:
    lda stamp_clipped
    beq brush_clip_done
    lda stamp_saved_width
    sta brush_width
    lda stamp_saved_height
    sta brush_height
    lda #0
    sta stamp_clipped
    rts
key_circle:
    jsr key_shift
    beq choose_filled_circle_far
    jmp choose_circle
choose_filled_circle_far:
    jmp choose_filled_circle
key_ellipse:
    jsr key_shift
    beq choose_filled_ellipse_far
    jmp choose_ellipse
choose_filled_ellipse_far:
    jmp choose_filled_ellipse
geometry_pen: .byte 0
geometry_filled: .byte 0
stamp_saved_width: .byte 0
stamp_saved_height: .byte 0
stamp_clipped: .byte 0

geometry_ram_address:
    lda g_vaddr
    sta work_ptr
    lda g_vaddr+1
    sta work_ptr+1
    ldy #0
    rts
geometry_ram_put:
    jsr geometry_ram_address
    lda g_seed_x
    sta (work_ptr),y
    iny
    lda g_seed_x+1
    sta (work_ptr),y
    iny
    lda g_seed_y
    sta (work_ptr),y
    rts
geometry_ram_get:
    jsr geometry_ram_address
    lda (work_ptr),y
    sta g_seed_x
    iny
    lda (work_ptr),y
    sta g_seed_x+1
    iny
    lda (work_ptr),y
    sta g_seed_y
    rts
geometry_snapshot: .byte 0

ui_palette_click:
    lda pointer_x
    sec
    sbc #24
    ldx #0
ui_palette_col:
    cmp #9
    bcc ui_palette_row
    sbc #9
    inx
    cpx #4
    bcs ui_panel_done_far
    bcc ui_palette_col
ui_palette_row:
    lda pointer_y
    sec
    sbc #167
    and #$f8
    lsr a
    sta temp
    txa
    ora temp
    tax
    lda buttons
    and #2
    beq ui_palette_fg
    stx background
    jmp render_status
ui_palette_fg:
    stx foreground
    jmp render_status
ui_panel_done_far:
    rts

ui_open_color:
    jmp palette_editor
ui_copy_bg:
    lda background
    sta foreground
    jmp render_status
ui_swap_colors:
    lda foreground
    ldx background
    stx foreground
    sta background
    jmp render_status
ui_about:
    jmp ui_about_window
ui_escape:
    lda rotation_mode
    beq ui_escape_menu
    jmp rotate_cancel
ui_escape_menu:
    jmp ui_close_menu

joy_caption_update:
    lda joy_step
    ora #48
    sta ui_joy_text+4
    rts
curve_cache_valid: .byte 0
curve_cache_index: .byte 0

rotate_ui_release:
    lda #0
    sta rotation_mode
    jsr brush_preview_hide
    clc
    rts

geometry_gradient:
    lda #$35
    sta $01
    jsr gradient_conic_bounds
    jmp geometry_bank_return
