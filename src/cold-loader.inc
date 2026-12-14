; Disk modules are read into staging RAM and validated before REU publication.
; No cold fetch is attempted from inside an executing large module.
cold_load:
    lda disk_device
    sta cold_saved_device
    lda name_length
    sta cold_saved_length
    ldx #11
cold_name_save:
    lda name_buffer,x
    sta cold_saved_name,x
    dex
    bpl cold_name_save
    jsr disk_enter
    lda module_device
    sta disk_device
    lda #4
    sta name_length
    ldx #2
cold_name:
    lda cold_name_prefix,x
    sta name_buffer,x
    dex
    bpl cold_name
    lda cold_id
    clc
    adc #48
    sta name_buffer+3
    lda #1
    sta disk_kind
    jsr cold_operation
    jsr session_close
    lda cold_saved_device
    sta disk_device
    lda cold_saved_length
    sta name_length
    ldx #11
cold_name_restore:
    lda cold_saved_name,x
    sta name_buffer,x
    dex
    bpl cold_name_restore
    jmp disk_leave
cold_operation:
    jsr open_session
    bcc cold_opened
    rts
cold_opened:
    ldx #2
    jsr $ffc6
    bcc cold_selected
    jmp serial_error
cold_selected:
    lda #0
    sta disk_eof
    sta cold_sum1
    sta cold_sum2
    jsr crc_init
    lda #0
    sta header_index
cold_header_read:
    jsr read_crc_byte
    bcc pr_wide_auto_34
    jmp cold_return
pr_wide_auto_34:
    ldx header_index
    sta file_header,x
    inc header_index
    lda header_index
    cmp #24
    bne cold_header_read
    jsr cold_validate
    bcc pr_wide_auto_36
    jmp cold_return
pr_wide_auto_36:
    lda #0
    sta io_ptr
    lda #$40
    sta io_ptr+1
    lda file_header+8
    sta cold_left
    lda file_header+9
    sta cold_left+1
cold_payload:
    jsr read_crc_byte
    bcc pr_wide_auto_38
    jmp cold_return
pr_wide_auto_38:
    ldy #0
    sta (io_ptr),y
    clc
    adc cold_sum1
    sta cold_sum1
    clc
    adc cold_sum2
    sta cold_sum2
    inc io_ptr
    bne cold_count
    inc io_ptr+1
cold_count:
    lda cold_left
    bne cold_low
    dec cold_left+1
cold_low:
    dec cold_left
    lda cold_left
    ora cold_left+1
    bne cold_payload
    lda cold_sum1
    cmp file_header+10
    beq pr_wide_auto_40
    jmp cold_crc_bad
pr_wide_auto_40:
    lda cold_sum2
    cmp file_header+11
    beq pr_wide_auto_42
    jmp cold_crc_bad
pr_wide_auto_42:
    jsr cold_check_crc
    bcs cold_return
    jsr close_data
    jsr check_dos
    bcs cold_return
    ; Neither module cache nor ready flag changes before all input validates.
    php
    sei
    lda #$35
    sta $01
    lda #0
    sta rk_cpu
    sta rk_offset
    lda #$40
    sta rk_cpu+1
    ldx cold_id
    lda module_source_hi,x
    sta rk_offset+1
    lda module_length_lo,x
    sta rk_length
    lda module_length_hi,x
    sta rk_length+1
    lda #$90
    jsr reu_dma
    ldx cold_id
    lda #1
    sta cold_cached-7,x
    lda #$36
    sta $01
    plp
    clc
cold_return:
    rts
cold_validate:
    php
    sei
    lda #$35
    sta $01
    jsr cold_validate_ram
    lda #$36
    sta $01
    bcs cold_validate_failed
    plp
    clc
    rts
cold_validate_failed:
    plp
    sec
    rts
cold_validate_ram:
    ldx #3
cold_magic_check:
    lda file_header,x
    cmp cold_magic,x
    bne cold_bad
    dex
    bpl cold_magic_check
    lda file_header+4
    cmp #1
    bne cold_bad
    lda file_header+5
    cmp cold_id
    bne cold_bad
    lda file_header+6
    bne cold_bad
    ldx cold_id
    lda file_header+7
    cmp module_dest_hi,x
    bne cold_bad
    lda file_header+8
    cmp module_length_lo,x
    bne cold_bad
    lda file_header+9
    cmp module_length_hi,x
    bne cold_bad
    lda file_header+10
    cmp module_checksum1,x
    bne cold_bad
    lda file_header+11
    cmp module_checksum2,x
    bne cold_bad
    ldx #7
cold_abi_check:
    lda file_header+12,x
    cmp cold_abi,x
    bne cold_bad
    dex
    bpl cold_abi_check
    ldx #3
cold_reserved_check:
    lda file_header+20,x
    bne cold_bad
    dex
    bpl cold_reserved_check
    clc
    rts
cold_bad:
    jmp header_error
cold_check_crc:
    jsr read_byte
    bcs cold_crc_return
    sta file_crc
    jsr read_byte
    bcs cold_crc_return
    cmp io_crc+1
    bne cold_crc_bad
    lda file_crc
    cmp io_crc
    bne cold_crc_bad
    lda disk_eof
    beq cold_trailing
    clc
cold_crc_return:
    rts
cold_trailing:
    jmp trailing_error
cold_crc_bad:
    jmp checksum_error
cold_magic: .text "KPM1"
cold_name_prefix: .text "KPM"
cold_suffix: .text ".KPM,S,R"
brush_suffix: .text ".KBR,S,W"
cold_saved_device: .byte 0
cold_saved_length: .byte 0
cold_saved_name: .text "            "
cold_left: .word 0
.include "build/module-abi.inc"
cold_sum1: .byte 0
cold_sum2: .byte 0
