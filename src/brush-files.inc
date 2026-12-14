; KBR1: 64 byte header, tightly packed 4-bit pixels, CRC16-CCITT.
; Artwork palette and undo are independent of brush file transactions.
br_dialog_save:
    lda #0
    beq br_dialog
br_dialog_load:
    lda #1
br_dialog:
    sta disk_kind
    jsr disk_enter
    lda #66
    sta extension_text+2
    lda #82
    sta extension_text+3
    jsr prompt_filename
    lda disk_result
    bne br_dialog_finish
    jsr operation_message
    jsr br_operation
    jmp dialog_result
br_dialog_finish:
    jmp dialog_finish
br_direct_save:
    lda #0
    beq br_direct
br_direct_load:
    lda #1
br_direct:
    sta disk_kind
    jsr disk_enter
    jsr br_operation
    jsr session_close
    jmp disk_leave
br_operation:
    lda disk_kind
    beq pr_wide_auto_44
    jmp br_read
pr_wide_auto_44:
    lda brush_valid
    bne br_write_valid
    jmp header_error
br_write_valid:
    php
    sei
    lda #$35
    sta $01
    jsr br_pack
    lda brush_palette_valid
    beq br_save_current_palette
    lda #7
    jsr brush_overlay
    ldx #47
br_save_brush_palette:
    lda $4800,x
    sta file_header+16,x
    dex
    bpl br_save_brush_palette
br_save_current_palette:
    lda #$36
    sta $01
    plp
    ldx #15
    lda #0
br_clear_header:
    sta file_header,x
    dex
    bpl br_clear_header
    ldx #3
br_set_magic:
    lda br_magic,x
    sta file_header,x
    dex
    bpl br_set_magic
    lda #1
    sta file_header+4
    lda brush_width
    sta file_header+5
    lda brush_height
    sta file_header+6
    lda brush_key
    sta file_header+7
    lda brush_handle
    sta file_header+8
    lda br_length
    sta file_header+9
    lda br_length+1
    sta file_header+10
    jsr open_session
    bcc br_write_open
    rts
br_write_open:
    ldx #2
    jsr $ffc9
    bcc br_write_selected
    jmp serial_error
br_write_selected:
    jsr crc_init
    lda #0
    sta header_index
br_write_header:
    ldx header_index
    lda file_header,x
    jsr write_crc_byte
    bcs br_return
    inc header_index
    lda header_index
    cmp #64
    bne br_write_header
    jsr br_payload_start
br_write_payload:
    ldy #0
    lda (io_ptr),y
    jsr write_crc_byte
    bcs br_return
    jsr br_payload_next
    bne br_write_payload
    lda io_crc
    jsr write_byte
    bcs br_return
    lda io_crc+1
    jsr write_byte
    bcs br_return
    jsr close_data
    jmp check_dos
br_read:
    jsr open_session
    bcc br_read_open
br_return:
    rts
br_read_open:
    ldx #2
    jsr $ffc6
    bcc br_read_selected
    jmp serial_error
br_read_selected:
    lda #0
    sta disk_eof
    sta header_index
    jsr crc_init
br_read_header:
    jsr read_crc_byte
    bcs br_return
    ldx header_index
    sta file_header,x
    inc header_index
    lda header_index
    cmp #64
    bne br_read_header
    jsr br_validate
    bcs br_return
    jsr br_payload_start
br_read_payload:
    jsr read_crc_byte
    bcs br_return
    ldy #0
    sta (io_ptr),y
    jsr br_payload_next
    bne br_read_payload
    jsr cold_check_crc
    bcs br_return
    jsr close_data
    jsr check_dos
    bcs br_return
    php
    sei
    lda #$35
    sta $01
    ; Preserve the old brush only after the complete replacement validates.
    jsr brush_store_spare
    lda file_header+5
    sta brush_width
    lda file_header+6
    sta brush_height
    lda file_header+7
    sta brush_key
    lda file_header+8
    sta brush_handle
    lda brush_width
    clc
    adc #1
    lsr a
    sta brush_stride
    jsr br_unpack
    lda #6
    jsr brush_overlay
    lda #1
    sta brush_valid
    sta ui_custom_selected
    lda #0
    sta brush_error
    lda #$36
    sta $01
    plp
    clc
    rts
br_validate:
    ldx #3
br_magic_check:
    lda file_header,x
    cmp br_magic,x
    bne br_invalid
    dex
    bpl br_magic_check
    lda file_header+4
    cmp #1
    bne br_invalid
    lda file_header+5
    sta new_width
    lda file_header+6
    sta new_height
    jsr br_validate_size
    bcs br_invalid
    lda file_header+7
    cmp #16
    bcs br_invalid
    lda file_header+8
    cmp #5
    bcs br_invalid
    lda file_header+9
    cmp brush_bytes
    bne br_invalid
    sta br_length
    lda file_header+10
    cmp brush_bytes+1
    bne br_invalid
    sta br_length+1
    ldx #11
br_reserved:
    lda file_header,x
    bne br_invalid
    inx
    cpx #16
    bne br_reserved
br_palette_check:
    lda file_header,x
    cmp #64
    bcs br_invalid
    inx
    cpx #64
    bne br_palette_check
    clc
    rts
br_invalid:
    jmp header_error
br_payload_start:
    lda #0
    sta io_ptr
    lda #$40
    sta io_ptr+1
    lda br_length
    sta br_left
    lda br_length+1
    sta br_left+1
    rts
br_payload_next:
    inc io_ptr
    bne br_payload_count
    inc io_ptr+1
br_payload_count:
    lda br_left
    bne br_payload_low
    dec br_left+1
br_payload_low:
    dec br_left
    lda br_left
    ora br_left+1
    rts
br_pack:
    lda brush_width
    clc
    adc #1
    lsr a
    sta new_stride
    sta math_a
    lda #0
    sta math_a+1
    sta math_b+1
    lda brush_height
    sta math_b
    jsr math_mul
    lda math_result
    sta br_length
    lda math_result+1
    sta br_length+1
    lda #0
    sta br_direction
    beq br_copy
br_unpack:
    lda #1
    sta br_direction
br_copy:
    lda #0
    sta work_ptr
    sta brush_row
    lda #$40
    sta work_ptr+1
br_copy_row:
    jsr brush_cache_row
    ldy #0
br_copy_pair:
    lda br_direction
    beq br_copy_out
    lda (work_ptr),y
    sta (cache_ptr),y
    jmp br_copy_next
br_copy_out:
    lda (cache_ptr),y
    sta (work_ptr),y
br_copy_next:
    iny
    cpy brush_stride
    bne br_copy_pair
    tya
    clc
    adc work_ptr
    sta work_ptr
    bcc br_copy_row_next
    inc work_ptr+1
br_copy_row_next:
    inc brush_row
    lda brush_row
    cmp brush_height
    bne br_copy_row
    rts
br_handle_dialog:
    jsr disk_enter
    lda #<br_handle_text
    ldy #>br_handle_text
    jsr print_string
br_handle_wait:
    jsr $ff9f
    jsr $ffe1
    beq br_handle_done
    jsr $ffe4
    cmp #13
    beq br_handle_done
    cmp #48
    bcc br_handle_wait
    cmp #53
    bcs br_handle_wait
    sec
    sbc #48
    sta brush_handle
br_handle_done:
    jmp disk_leave
br_magic: .text "KBR1"
br_length: .word 0
br_left: .word 0
br_direction: .byte 0
br_prompt:
.byte 147
.text "KAWARI PAINT - CUSTOM BRUSH"
.byte 13,13
.text "KBR: PIXELS + KEY + HANDLE + RGB"
.byte 13,13,13,13
.text "  DEVICE:     F7 TO CHANGE (8-11)"
.byte 13,13,13,13
.text "  ENTER: ACCEPT    RUN/STOP: CANCEL"
.byte 0
br_load_text: .text "LOAD BRUSH - KEEPS PICTURE PALETTE"
.byte 0
br_handle_text:
.byte 147
.text "BRUSH HANDLE"
.byte 13,13
.text "1 CENTER"
.byte 13,13
.text "0 TOP LEFT       2 TOP RIGHT"
.byte 13,13
.text "3 BOTTOM LEFT    4 BOTTOM RIGHT"
.byte 13,13
.text "CHOOSE 0-4 / RETURN OR STOP: CANCEL"
.byte 0

; KERNAL serial routines can return with IRQ enabled. Always guard banked RAM.
br_validate_size:
    php
    sei
    lda #$35
    sta $01
    jsr validate_brush_size
    lda #$36
    sta $01
    bcs br_validate_size_bad
    plp
    clc
    rts
br_validate_size_bad:
    plp
    sec
    rts
