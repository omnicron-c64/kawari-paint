; Small resident dispatchers; UI code is loaded from pinned REU storage.
render_ui:
    lda #0
    jmp ui_module_call
menu_capture:
    lda #1
    jmp ui_module_call
menu_region_copy:
    lda #2
    jmp ui_module_call
ui_cache_save:
    lda #3
    jmp ui_module_call
ui_cache_show:
    lda #4
    jmp ui_module_call
layer_display_cached:
    lda #5
    jmp ui_module_call
menu_cached_render:
    lda ui_menu
    beq ui_module_done
    lda #6
    jmp ui_module_call
ui_module_call:
    sta ui_module_action
    stx ui_module_arg
    lda ui_module_depth
    beq ui_module_outer
    jmp $cb00
ui_module_outer:
    lda reu_kernel_ready
    cmp #1
    bne ui_module_rejected
    lda module_busy
    bne ui_module_rejected
    ldy #$38
    lda #$90
    jsr reu_workspace
    lda #6
    jsr module_load
    bcs ui_module_restore
    inc ui_module_depth
    jsr $cb00
    dec ui_module_depth
ui_module_restore:
    lda module_error
    beq ui_module_no_error
    lda #0
    sta ui_menu
    sta menu_cache_valid
ui_module_no_error:
    ldy #$38
    lda #$91
    jsr reu_workspace
    jmp module_report_error
ui_module_rejected:
    lda #1
    sta module_error
    lda #0
    sta ui_menu
    sta menu_cache_valid
    jmp module_report_error
ui_module_done:
    rts
ui_module_action: .byte 0
ui_module_arg: .byte 0
ui_module_depth: .byte 0
menu_cache_valid: .byte 0
menu_cache_command: .byte 0
menu_cache_x: .byte 0
menu_cache_y: .byte 0
menu_cache_end: .byte 0
menu_cache_width: .byte 0
menu_cache_owner: .byte 0
ui_cache_part: .byte 0
