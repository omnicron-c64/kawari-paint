; Four-layer requester shares the safe KERNAL/modal context with project I/O.
project_layers:
    jsr disk_enter
    lda #1
    sta layer_composite_reu
    php
    sei
    lda #$35
    sta $01
    ; $0340-$03ff is saved requester RAM, outside the text page and
    ; KERNAL vectors. Never put fallback sprite masks inside $0400-$07e7.
    ldx #0
    ldy #0
    lda pointer_cap
    bne lp_pointer_copy
    ldy #64
lp_pointer_copy:
    lda pointer_patterns,y
    sta $0340,x
    iny
    inx
    cpx #192
    bne lp_pointer_copy
    lda #13
    sta $07f8
    lda #14
    sta $07f9
    lda #15
    sta $07fa
    lda #7
    ldx pointer_cap
    beq lp_pointer_enabled
    ; low_save occupies VRAM $fa00-$feff, including normal pointer $fd00.
    ; Active coverage is safely in REU while modal, so lend $0600-$067f
    ; to the extra planes until layer_fetch_active restores the mask.
    lda #0
    sta $d035
    sta $d036
    sta $d039
    lda #6
    sta $d03a
    lda #1
    sta $d03f
    ldx #0
lp_pointer_extra:
    lda pointer_patterns+128,x
    ora pointer_patterns+192,x
    sta $d03b
    inx
    cpx #64
    bne lp_pointer_extra
    lda #0
lp_pointer_extra_zero:
    sta $d03b
    dex
    bne lp_pointer_extra_zero
    sta $d03f
    ; ($1ff + $0d) & $1ff = $00c; $00c * 128 = $0600.
    lda #$ff
    ldy #$e8
    jsr worker_register
    lda #1
lp_pointer_enabled:
    sta $d015
    ; CINT initializes sprite colors too; restore the pointer palette group.
    lda #0
    sta $d027
    sta $d01c
    sta $d01d
    sta $d017
    lda #1
    sta $d028
    lda #2
    sta $d029
    jsr mouse_baseline
    lda #$36
    sta $01
    plp
    lda #3
    sta lp_buttons
lp_draw:
    clc
    ldx #0
    ldy #0
    jsr $fff0
    lda #<lp_title
    ldy #>lp_title
    jsr print_string
    lda #0
    sta lp_i
lp_layer_row:
    lda lp_i
    asl a
    clc
    adc #4
    tax
    ldy #1
    clc
    jsr $fff0
    lda lp_i
    clc
    adc #49
    jsr $ffd2
    lda #32
    jsr $ffd2
    lda lp_i
    cmp layer_active
    bne lp_not_active
    lda #42
    bne lp_active_mark
lp_not_active:
    lda #32
lp_active_mark:
    jsr $ffd2
    lda #32
    jsr $ffd2
    lda lp_i
    asl a
    asl a
    asl a
    sta lp_name
    lda #8
    sta lp_chars
lp_name_char:
    ldx lp_name
    lda layer_names,x
    jsr $ffd2
    inc lp_name
    dec lp_chars
    bne lp_name_char
    lda #<lp_open_control
    ldy #>lp_open_control
    jsr print_string
    ldx lp_i
    lda ui_bit_masks,x
    and layer_visible
    beq lp_hidden
    lda #86
    bne lp_visibility
lp_hidden:
    lda #45
lp_visibility:
    jsr $ffd2
    lda #<lp_between_controls
    ldy #>lp_between_controls
    jsr print_string
    ldx lp_i
    lda ui_bit_masks,x
    and layer_locked
    beq lp_unlocked
    lda #76
    bne lp_lock_mark
lp_unlocked:
    lda #45
lp_lock_mark:
    jsr $ffd2
    lda #93
    jsr $ffd2
    inc lp_i
    lda lp_i
    cmp #4
    beq layer_panel_far_10
    jmp layer_panel_far_2
layer_panel_far_10:
    jmp layer_panel_far_0
layer_panel_far_2:
    jmp lp_layer_row
layer_panel_far_0:
    clc
    ldx #12
    ldy #0
    jsr $fff0
    lda #<lp_order_label
    ldy #>lp_order_label
    jsr print_string
    lda #0
    sta lp_i
lp_order_display:
    ldx lp_i
    lda layer_order,x
    clc
    adc #49
    jsr $ffd2
    lda #32
    jsr $ffd2
    inc lp_i
    lda lp_i
    cmp #4
    bne lp_order_display
    lda #13
    jsr $ffd2
    lda #<lp_erase_label
    ldy #>lp_erase_label
    jsr print_string
    lda layer_erase
    clc
    adc #48
    jsr $ffd2
    lda #<lp_pickup_label
    ldy #>lp_pickup_label
    jsr print_string
    lda layer_pickup_visible
    clc
    adc #48
    jsr $ffd2
    lda #<lp_help
    ldy #>lp_help
    jsr print_string
    clc
    ldx #23
    ldy #0
    jsr $fff0
    lda #<lp_close_label
    ldy #>lp_close_label
    jsr print_string
    lda #$1b
    sta $d011
lp_poll:
    jsr lp_pointer_poll
    bcc lp_keyboard
    jmp lp_mouse_click
lp_keyboard:
    jsr $ff9f
    jsr $ffe1
    beq lp_close
    jsr $ffe4
    beq lp_poll
    cmp #13
    beq lp_close
    cmp #27
    beq lp_close
    cmp #49
    bcc lp_command
    cmp #53
    bcs lp_command
    sec
    sbc #49
    sta layer_active
    jmp lp_draw
lp_command:
    and #$7f
    cmp #86
    beq lp_toggle_visible
    cmp #76
    beq lp_toggle_lock
    cmp #69
    beq lp_toggle_erase
    cmp #78
    beq lp_rename
    cmp #80
    bne layer_panel_branch_0
    jmp lp_pickup
layer_panel_branch_0:
    cmp #67
    bne layer_panel_branch_1
    jmp lp_compact_visible
layer_panel_branch_1:
    cmp #65
    bne layer_panel_branch_2
    jmp lp_compact_all
layer_panel_branch_2:
    cmp #85
    bne layer_panel_far_11
    jmp lp_raise
layer_panel_far_11:
    cmp #68
    bne layer_panel_far_12
    jmp lp_lower
layer_panel_far_12:
    jmp lp_poll
lp_close:
    jmp disk_leave
lp_toggle_visible:
    ldx layer_active
    lda ui_bit_masks,x
    eor layer_visible
    sta layer_visible
    jmp lp_draw
lp_toggle_lock:
    ldx layer_active
    lda ui_bit_masks,x
    eor layer_locked
    sta layer_locked
    jmp lp_draw
lp_toggle_erase:
    lda layer_erase
    eor #1
    sta layer_erase
    jmp lp_draw
lp_rename:
    lda #<lp_name_prompt
    ldy #>lp_name_prompt
    jsr print_string
    lda #0
    sta lp_chars
    ldx #7
    lda #32
lp_name_blank:
    sta lp_new_name,x
    dex
    bpl lp_name_blank
lp_name_poll:
    jsr $ff9f
    jsr $ffe1
    beq lp_name_cancel
    jsr $ffe4
    beq lp_name_poll
    cmp #13
    beq lp_name_accept
    cmp #27
    beq lp_name_cancel
    cmp #20
    beq lp_name_delete
    and #127
    cmp #32
    bcc lp_name_poll
    cmp #96
    bcs lp_name_poll
    ldx lp_chars
    cpx #8
    bcs lp_name_poll
    sta lp_new_name,x
    inc lp_chars
    jsr $ffd2
    jmp lp_name_poll
lp_name_delete:
    lda lp_chars
    beq lp_name_poll
    dec lp_chars
    ldx lp_chars
    lda #32
    sta lp_new_name,x
    lda #20
    jsr $ffd2
    jmp lp_name_poll
lp_name_accept:
    lda layer_active
    asl a
    asl a
    asl a
    tax
    ldy #0
lp_name_save:
    lda lp_new_name,y
    sta layer_names,x
    inx
    iny
    cpy #8
    bne lp_name_save
lp_name_cancel:
    jmp lp_draw
lp_pickup:
    lda layer_pickup_visible
    eor #1
    sta layer_pickup_visible
    jmp lp_draw
lp_compact_visible:
    ldx layer_active
    lda ui_bit_masks,x
    and layer_visible
    bne lp_compact_active_visible
    jmp lp_poll
lp_compact_active_visible:
    lda layer_visible
    jmp lp_compact
lp_compact_all:
    lda #15
lp_compact:
    sta lp_merge
    ; A locked destination or locked source makes compaction atomic/no-op.
    ldx layer_active
    lda ui_bit_masks,x
    ora lp_merge
    and layer_locked
    beq layer_panel_far_13
    jmp lp_poll
layer_panel_far_13:
    lda lp_merge
    bne layer_panel_far_14
    jmp lp_poll
layer_panel_far_14:
    php
    sei
    lda #$35
    sta $01
    jsr snapshot_from_reu
    lda layer_visible
    sta lp_old_visible
    lda lp_merge
    sta layer_visible
    jsr layer_dirty_all
    jsr layer_compose
    lda lp_old_visible
    sta layer_visible
    lda #$36
    sta $01
    plp
    ; Pixels are flattened; coverage is the union of merged layers.
    lda #7
    sta ps_source
    lda layer_active
    clc
    adc #2
    sta ps_dest
    lda #0
    sta ps_offset
    sta ps_offset+1
    sta ps_left
    lda #$7d
    sta ps_left+1
lp_compact_pixels:
    jsr ps_chunk_size
    lda ps_source
    sta ps_owner
    lda #$91
    jsr ps_dma
    lda ps_dest
    sta ps_owner
    lda #$90
    jsr ps_dma
    jsr ps_advance
    bne lp_compact_pixels
    lda #0
    sta lp_mask_offset
    lda #$7d
    sta lp_mask_offset+1
    lda #200
    sta lp_rows
lp_merge_mask_row:
    lda #0
    ldx #39
lp_union_clear:
    sta $4100,x
    dex
    bpl lp_union_clear
    lda #0
    sta lp_i
lp_union_layer:
    ldx lp_i
    lda ui_bit_masks,x
    and lp_merge
    beq lp_union_next
    txa
    clc
    adc #2
    sta ps_owner
    lda lp_mask_offset
    sta ps_offset
    lda lp_mask_offset+1
    sta ps_offset+1
    lda #40
    sta ps_chunk
    lda #0
    sta ps_chunk+1
    lda #$91
    jsr ps_dma
    ldx #39
lp_union_byte:
    lda $4000,x
    ora $4100,x
    sta $4100,x
    dex
    bpl lp_union_byte
    lda #0
    ldx #39
lp_source_clear:
    sta $4000,x
    dex
    bpl lp_source_clear
    lda #$90
    jsr ps_dma
lp_union_next:
    inc lp_i
    lda lp_i
    cmp #4
    bne lp_union_layer
    ldx #39
lp_union_to_buffer:
    lda $4100,x
    sta $4000,x
    dex
    bpl lp_union_to_buffer
    lda layer_active
    clc
    adc #2
    sta ps_owner
    lda #$90
    jsr ps_dma
    lda lp_mask_offset
    clc
    adc #40
    sta lp_mask_offset
    bcc lp_merge_mask_no_carry
    inc lp_mask_offset+1
lp_merge_mask_no_carry:
    dec lp_rows
    beq layer_panel_far_15
    jmp lp_merge_mask_row
layer_panel_far_15:
    lda lp_merge
    eor #255
    and layer_visible
    sta layer_visible
    ldx layer_active
    lda ui_bit_masks,x
    ora layer_visible
    sta layer_visible
    jmp lp_draw
lp_raise:
    lda #1
    bne lp_reorder
lp_lower:
    lda #255
lp_reorder:
    sta lp_step
    ldx #0
lp_find_order:
    lda layer_order,x
    cmp layer_active
    beq lp_order_found
    inx
    cpx #4
    bne lp_find_order
    jmp lp_poll
lp_order_found:
    txa
    clc
    adc lp_step
    cmp #4
    bcs lp_order_done
    tay
    lda layer_order,y
    sta layer_order,x
    lda layer_active
    sta layer_order,y
lp_order_done:
    jmp lp_draw
project_export:
    lda #0
    sta disk_kind
    jmp disk_dialog
project_export_file:
    jsr disk_enter
    jsr ps_export
    jsr session_close
    jmp disk_leave
ps_save_dispatch:
    lda project_action
    cmp #5
    beq ps_export
    jmp save_operation
ps_export:
    lda #0
    sta disk_kind
    jsr open_session
    bcc ps_export_opened
    rts
ps_export_opened:
    ldx #2
    jsr $ffc9
    bcc ps_export_selected
    jmp serial_error
ps_export_selected:
    jsr crc_init
    ldx #15
ps_export_header_fixed:
    lda native_header,x
    sta ps_header,x
    dex
    bpl ps_export_header_fixed
    lda foreground
    sta ps_header+12
    lda background
    sta ps_header+13
    ldx #47
ps_export_palette:
    lda session_palette,x
    sta ps_header+16,x
    dex
    bpl ps_export_palette
    lda #0
    sta ps_header_index
ps_export_header:
    ldx ps_header_index
    lda ps_header,x
    jsr write_crc_byte
    bcs ps_export_failed
    inc ps_header_index
    lda ps_header_index
    cmp #64
    bne ps_export_header
    lda #7
    sta ps_owner
    lda #0
    sta ps_offset
    sta ps_offset+1
    sta ps_left
    lda #$7d
    sta ps_left+1
ps_export_chunk:
    jsr ps_chunk_size
    lda #$91
    jsr ps_dma
    lda #0
    sta ps_pos
ps_export_byte:
    ldx ps_pos
    lda $4000,x
    jsr write_crc_byte
    bcs ps_export_failed
    inc ps_pos
    bne ps_export_byte
    jsr ps_advance
    bne ps_export_chunk
    lda io_crc
    jsr write_byte
    bcs ps_export_failed
    lda io_crc+1
    jsr write_byte
    bcs ps_export_failed
    jsr close_data
    jmp check_dos
ps_export_failed:
    jmp save_failed
lp_title:
.text "KAWARI PAINT - LAYERS"
.byte 13
.text "CLICK NAME TO SELECT. V SHOWS, L LOCKS"
.byte 13,0
lp_help:
.byte 13,13
.text "1-4 SELECT  V SHOW/HIDE  L LOCK N NAME"
.byte 13
.text "U/D RAISE/LOWER  E COVERAGE ERASER"
.byte 13
.text "C COMPACT VISIBLE  A COMPACT ALL"
.byte 13
.text "COMPACTION IS UNDOABLE. LOCKS PROTECT."
.byte 13
.text "P PICKUP SOURCE 0 ACTIVE / 1 VISIBLE"
.byte 0
lp_name_prompt:
.byte 13
.text "NEW NAME (8 CHARS): "
.byte 0
lp_new_name: .text "        "
lp_order_label: .text "ORDER BOTTOM TO TOP: "
.byte 0
lp_erase_label: .text "COVERAGE ERASER: "
.byte 0
lp_pickup_label: .text " PICKUP: "
.byte 0
lp_i: .byte 0
lp_name: .byte 0
lp_chars: .byte 0
lp_step: .byte 0
lp_merge: .byte 0
lp_old_visible: .byte 0
lp_rows: .byte 0
lp_mask_offset: .word 0

; Native input under RAM banking, with KERNAL's ZP/CIA state protected.
; The requester pointer uses the existing enhanced/fallback sprite artwork.
lp_pointer_poll:
    jsr frame_wait
    php
    sei
    lda $e9
    pha
    lda #$35
    sta $01
    lda #$c0
    sta $dc02
    lda #0
    sta $dc03
    lda #$40
    sta $dc00
    jsr input
    jsr cursor
    lda #$36
    sta $01
    pla
    sta $e9
    lda #$ff
    sta $dc02
    sta $dc00
    plp
lp_click_edge:
    lda lp_buttons
    eor #$ff
    and buttons
    and #1
    tax
    lda buttons
    sta lp_buttons
    txa
    beq lp_pointer_no_click
    sec
    rts
lp_pointer_no_click:
    clc
    rts
lp_mouse_click:
    lda pointer_y
    cmp #32
    bcc lp_mouse_ignore
    cmp #88
    bcs lp_mouse_close_test
    sec
    sbc #32
    lsr a
    lsr a
    lsr a
    tax
    and #1
    bne lp_mouse_ignore
    txa
    lsr a
    sta lp_i
    lda pointer_x+1
    bne lp_mouse_ignore
    lda pointer_x
    cmp #8
    bcc lp_mouse_ignore
    cmp #112
    bcc lp_mouse_select
    cmp #136
    bcc lp_mouse_visible
    cmp #144
    bcc lp_mouse_ignore
    cmp #168
    bcc lp_mouse_lock
lp_mouse_ignore:
    jmp lp_poll
lp_mouse_select:
    lda lp_i
    sta layer_active
    jmp lp_draw
lp_mouse_visible:
    ldx lp_i
    lda ui_bit_masks,x
    eor layer_visible
    sta layer_visible
    jmp lp_draw
lp_mouse_lock:
    ldx lp_i
    lda ui_bit_masks,x
    eor layer_locked
    sta layer_locked
    jmp lp_draw
lp_mouse_close_test:
    cmp #184
    bcc lp_mouse_ignore
    cmp #192
    bcs lp_mouse_ignore
    lda pointer_x+1
    bne lp_mouse_ignore
    lda pointer_x
    cmp #128
    bcc lp_mouse_ignore
    cmp #200
    bcs lp_mouse_ignore
    jmp lp_close
lp_open_control: .text " ["
.byte 0
lp_between_controls: .text "] ["
.byte 0
lp_buttons: .byte 3
lp_close_label: .text "RETURN OR CLICK [ CLOSE ] TO PAINT"
.byte 0
