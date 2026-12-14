; Bounded paths share the inactive disk/fill workspace, never the brush cache.
p_xlo = $c800
p_xhi = $c900
p_y = $ca00
p_hitlo = $cb00
p_hithi = $cc00
p_hitfrac = $cd00
choose_polygon:
    jsr key_shift
    beq choose_filled_polygon
    lda #13
    jmp select_tool
choose_filled_polygon:
    lda #14
    jmp select_tool
choose_freefill:
    lda #15
    jmp select_tool
path_dispatch:
    lda ui_menu
    bne path_pass
    lda tool
    cmp #13
    bcc path_pass
    jsr inside
    bcs path_inside
    lda p_active
    beq path_pass
    lda tool
    cmp #15
    bne path_out_polygon
    jmp path_inside
path_out_polygon:
    lda buttons
    bne path_branch_fix_1
    sec
    rts
path_branch_fix_1:
    lda last_buttons
    beq path_branch_fix_2
    sec
    rts
path_branch_fix_2:
    jsr path_cancel
path_pass:
    clc
    rts
path_finish_jump:
    jmp path_commit
path_inside:
    lda p_active
    bne path_active_input
    lda buttons
    bne path_branch_fix_3
    sec
    rts
path_branch_fix_3:
    lda last_buttons
    beq path_branch_fix_4
    sec
    rts
path_branch_fix_4:
    lda #0
    sta p_count
    lda #255
    sta p_miny
    lda #0
    sta p_maxy
    sta ui_notice
    sta ui_notice+1
    jsr render_status
    jsr drawing_ink
    lda ink
    sta gesture_ink
    lda buttons
    sta p_buttons
    lda #1
    sta p_active
    sta preview_active
    jsr path_append
    jmp path_feedback
path_active_input:
    lda tool
    cmp #15
    bne path_polygon_input
    lda buttons
    bne path_freehand_held
    jsr path_changed
    beq path_freehand_finish
    jsr path_erase
    jsr path_append
    bcc path_more_branch_0
    sec
    rts
path_more_branch_0:
    lda pointer_x
    sta end_x
    lda pointer_x+1
    sta end_x+1
    lda pointer_y
    sta end_y
path_freehand_finish:
    jmp path_commit
path_freehand_held:
    jsr path_changed
    beq path_consumed
    jsr path_erase
    jsr path_append
    bcs path_consumed
    jmp path_feedback
path_polygon_input:
    lda buttons
    beq path_hover
    lda last_buttons
    bne path_hover
    lda buttons
    and #2
    beq path_more_branch_1
    jmp path_finish_jump
path_more_branch_1:
    lda p_count
    cmp #3
    bcc path_polygon_add
    lda pointer_x
    cmp p_xlo
    bne path_polygon_add
    lda pointer_x+1
    cmp p_xhi
    bne path_polygon_add
    lda pointer_y
    cmp p_y
    bne path_branch_fix_5
    jmp path_finish_jump
path_branch_fix_5:
path_polygon_add:
    jsr path_erase
    jsr path_append
    bcs path_consumed
    jmp path_feedback
path_hover:
    jsr path_changed
    beq path_consumed
    jsr path_erase
path_feedback:
    lda pointer_x
    sta end_x
    lda pointer_x+1
    sta end_x+1
    lda pointer_y
    sta end_y
    lda #1
    sta preview_mode
    jsr path_render
    lda #0
    sta preview_mode
path_consumed:
    sec
    rts
path_changed:
    lda pointer_x
    cmp end_x
    bne path_changed_done
    lda pointer_x+1
    cmp end_x+1
    bne path_changed_done
    lda pointer_y
    cmp end_y
path_changed_done:
    rts
path_append:
    ldx p_count
    cpx #255
    bne path_append_ok
    jsr path_cancel
    lda #<ui_path_limit
    sta ui_notice
    lda #>ui_path_limit
    sta ui_notice+1
    jsr render_status
    sec
    rts
path_append_ok:
    lda pointer_x
    sta p_xlo,x
    lda pointer_x+1
    sta p_xhi,x
    lda pointer_y
    sta p_y,x
    cmp p_miny
    bcs path_min_ok
    sta p_miny
path_min_ok:
    cmp p_maxy
    bcc path_max_ok
    sta p_maxy
path_max_ok:
    inc p_count
    clc
    rts
path_erase:
    lda #2
    sta preview_mode
    jsr path_render
    lda #0
    sta preview_mode
    rts
path_cancel:
    lda p_active
    beq path_reset
    jsr path_erase
path_reset:
    lda #0
    sta p_active
    sta preview_active
    sta stroke
    rts
path_start_vertex:
    lda p_xlo,x
    sta draw_x
    lda p_xhi,x
    sta draw_x+1
    lda p_y,x
    sta draw_y
    rts
path_target_vertex:
    lda p_xlo,x
    sta target_x
    lda p_xhi,x
    sta target_x+1
    lda p_y,x
    sta target_y
    rts
path_render:
    lda #0
    sta p_i
path_render_edge:
    ldx p_i
    jsr path_start_vertex
    inc p_i
    lda p_i
    cmp p_count
    bcs path_render_last
    tax
    jsr path_target_vertex
    jsr line
    jmp path_render_edge
path_render_last:
    lda preview_mode
    beq path_render_close
    lda end_x
    sta target_x
    lda end_x+1
    sta target_x+1
    lda end_y
    sta target_y
    jsr line
path_render_close:
    ldx #0
    jsr path_target_vertex
    jmp line
path_commit:
    jsr path_erase
    lda p_count
    cmp #3
    bcc path_commit_empty
    jsr snapshot
    lda pen_radius
    sta p_saved_pen
    lda ui_custom_selected
    sta p_saved_custom
    lda buttons
    sta p_saved_buttons
    lda p_buttons
    sta buttons
    lda gesture_ink
    sta ink
    lda tool
    cmp #13
    beq path_commit_outline
    lda #0
    sta pen_radius
    sta ui_custom_selected
path_commit_outline:
    jsr path_render
    lda tool
    cmp #13
    beq path_commit_restore
    jsr path_fill
path_commit_restore:
    lda p_saved_pen
    sta pen_radius
    lda p_saved_custom
    sta ui_custom_selected
    lda p_saved_buttons
    sta buttons
path_commit_empty:
    jsr path_reset
    lda buttons
    beq path_commit_unlocked
    lda #1
path_commit_unlocked:
    sta input_lock
    sec
    rts
; Even-odd scan conversion at integer rows, with half-open edge Y ranges.
; Boundary is drawn separately, so horizontal/bottom edges remain inclusive.
path_fill:
    lda #1
    sta geometry_active
    lda #0
    sta geometry_abort
    sta geometry_no_display
    lda p_miny
    sta p_row
path_fill_row:
    lda #0
    sta p_hits
    sta p_i
path_edge_loop:
    lda p_i
    sta p_lo
    clc
    adc #1
    cmp p_count
    bcc path_edge_next
    lda #0
path_edge_next:
    sta p_hi
    tax
    ldy p_lo
    lda p_y,y
    cmp p_y,x
    beq path_edge_skip
    bcc path_edge_sorted
    stx p_lo
    sty p_hi
path_edge_sorted:
    ldx p_lo
    lda p_row
    cmp p_y,x
    bcc path_edge_skip
    ldx p_hi
    cmp p_y,x
    bcs path_edge_skip
    jsr path_intersection
    jsr path_insert
path_edge_skip:
    inc p_i
    lda p_i
    cmp p_count
    bcc path_edge_loop
    lda #0
    sta p_pair
path_span_loop:
    ldx p_pair
    cpx p_hits
    bcs path_row_done
    lda p_hitlo,x
    clc
    adc p_hitfrac,x
    sta fill_left
    lda p_hithi,x
    adc #0
    sta fill_left+1
    inx
    lda p_hitlo,x
    sta fill_right
    lda p_hithi,x
    sta fill_right+1
    lda fill_right
    sec
    sbc fill_left
    lda fill_right+1
    sbc fill_left+1
    bcc path_span_skip
    lda p_row
    sta fill_row
    sta fill_bottom
    jsr filled_x_ready
path_span_skip:
    inc p_pair
    inc p_pair
    jmp path_span_loop
path_row_done:
    jsr geometry_poll
    lda #$35
    sta $01
    lda geometry_abort
    bne path_fill_done
    inc p_row
    lda p_row
    cmp p_maxy
    bcs path_branch_fix_6
    jmp path_fill_row
path_branch_fix_6:
path_fill_done:
    lda #0
    sta geometry_active
    rts
; Stable insertion: floor X, then fractional bit; exact integers sort first.
path_insert:
    ldx p_hits
path_insert_loop:
    cpx #0
    beq path_insert_here
    lda p_hithi-1,x
    cmp p_cross+1
    bcc path_insert_here
    bne path_insert_shift
    lda p_hitlo-1,x
    cmp p_cross
    bcc path_insert_here
    bne path_insert_shift
    lda p_hitfrac-1,x
    cmp p_fraction
    bcc path_insert_here
    beq path_insert_here
path_insert_shift:
    lda p_hitlo-1,x
    sta p_hitlo,x
    lda p_hithi-1,x
    sta p_hithi,x
    lda p_hitfrac-1,x
    sta p_hitfrac,x
    dex
    jmp path_insert_loop
path_insert_here:
    lda p_cross
    sta p_hitlo,x
    lda p_cross+1
    sta p_hithi,x
    lda p_fraction
    sta p_hitfrac,x
    inc p_hits
    rts
p_active: .byte 0
p_count: .byte 0
p_buttons: .byte 0
p_i: .byte 0
p_lo: .byte 0
p_hi: .byte 0
p_row: .byte 0
p_miny: .byte 0
p_maxy: .byte 0
p_hits: .byte 0
p_pair: .byte 0
p_negative: .byte 0
p_fraction: .byte 0
p_cross: .word 0
p_saved_pen: .byte 0
p_saved_custom: .byte 0
p_saved_buttons: .byte 0
