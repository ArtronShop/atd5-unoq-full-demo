# QRB2210 / QCM2290 TLMM IO MUX (UNO Q)

Source: Linux `drivers/pinctrl/qcom/pinctrl-qcm2290.c` (function f0 = plain GPIO, f1..f9 = alternate functions).
Board column: Arduino UNO Q schematic ABX00162 and datasheet pin maps. All SoC pins are 1.8 V.

| GPIO | UNO Q header / net | f1 | f2 | f3 | f4 | f5 | f6 | f7 | f8 | f9 |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | JMISC 37 · SOC_GPIO_0_SE0 | qup0 | m_voc | ddr_bist |  | phase_flag | qdss_gpio | atest |  |  |
| 1 | JMISC 39 · SOC_GPIO_1_SE0 | qup0 | mpm_pwr | ddr_bist |  | phase_flag | qdss_gpio | atest |  |  |
| 2 | JMISC 41 · SOC_GPIO_2_SE0 | qup0 | ddr_bist |  | phase_flag | qdss_gpio | dac_calib | atest |  |  |
| 3 | JMISC 43 · SOC_GPIO_3_SE0 | qup0 | ddr_bist |  | phase_flag | qdss_gpio | dac_calib | atest |  |  |
| 4 | internal · USB_I2C_SDA (ANX7625) | qup1 | cri_trng0 |  | phase_flag | dac_calib | atest |  |  |  |
| 5 | internal · USB_I2C_SCL (ANX7625) | qup1 | cri_trng1 |  | phase_flag | dac_calib | atest |  |  |  |
| 6 |  | qup2 |  | phase_flag | dac_calib | atest |  |  |  |  |
| 7 |  | qup2 |  |  |  |  |  |  |  |  |
| 8 |  | qup3 | pbs_out | pll_bist |  | qdss_gpio |  | tsense_pwm |  |  |
| 9 |  | qup3 | pbs_out | pll_bist |  | qdss_gpio |  |  |  |  |
| 10 |  | qup3 | agera_pll |  | pbs0 | qdss_gpio |  |  |  |  |
| 11 |  | qup3 | agera_pll |  | pbs1 | qdss_gpio |  |  |  |  |
| 12 | JCTL · SE4 debug UART TX | qup4 | tgu_ch0 |  |  |  |  |  |  |  |
| 13 | JCTL · SE4 debug UART RX | qup4 | tgu_ch1 |  |  |  |  |  |  |  |
| 14 |  | qup5 | tgu_ch2 |  | phase_flag | qdss_gpio | dac_calib |  |  |  |
| 15 |  | qup5 | tgu_ch3 |  | phase_flag | qdss_gpio | dac_calib |  |  |  |
| 16 |  | qup5 |  | phase_flag | qdss_gpio | dac_calib |  |  |  |  |
| 17 |  | qup5 |  | phase_flag | qdss_gpio | dac_calib |  |  |  |  |
| 18 | JMISC 49 · SOC_GPIO18 | sdc2_tb | cri_trng | pbs2 | qdss_gpio |  | pwm_0 |  |  |  |
| 19 |  | sdc1_tb | pbs3 | qdss_gpio |  |  |  |  |  |  |
| 20 | JMEDIA 16 · SOC_CAM_MCLK0 | cam_mclk | pbs4 | qdss_gpio |  |  |  |  |  |  |
| 21 | JMEDIA 18 · SOC_CAM_MCLK1 | cam_mclk | adsp_ext | pbs5 | qdss_gpio |  |  |  |  |  |
| 22 | JMEDIA 53 · CCI_I2C_SDA0 | cci_i2c | prng_rosc |  | pbs6 | phase_flag | qdss_gpio | dac_calib | atest |  |
| 23 | JMEDIA 51 · CCI_I2C_SCL0 | cci_i2c | prng_rosc |  | pbs7 | phase_flag | qdss_gpio | dac_calib | atest |  |
| 24 |  | cci_timer1 | gcc_gp1 |  | pbs8 | phase_flag | qdss_gpio | dac_calib | atest |  |
| 25 |  | cci_async | cci_timer0 |  | pbs9 | phase_flag | qdss_gpio | dac_calib | atest |  |
| 26 |  |  | pbs10 | phase_flag | qdss_gpio | dac_calib | atest | vsense_trigger |  |  |
| 27 |  | cam_mclk | qdss_cti |  |  |  |  |  |  |  |
| 28 | JMISC 51 · SOC_GPIO28 | cam_mclk | cci_timer2 | qdss_cti |  | pwm_1 |  |  |  |  |
| 29 | JMEDIA 22 · CCI_I2C_SDA1 | cci_i2c |  | phase_flag | dac_calib | atest |  |  |  |  |
| 30 | JMEDIA 24 · CCI_I2C_SCL1 | cci_i2c |  | phase_flag | dac_calib | atest |  |  |  |  |
| 31 |  | gp_pdm0 |  | phase_flag | dac_calib | atest |  |  |  |  |
| 32 |  | cci_timer3 | gp_pdm1 |  | phase_flag | dac_calib | atest |  |  |  |
| 33 |  | gp_pdm2 |  | phase_flag | dac_calib | atest |  |  |  |  |
| 34 |  |  |  |  |  |  |  |  |  |  |
| 35 |  |  | phase_flag |  |  |  |  |  |  |  |
| 36 |  |  | phase_flag |  |  |  |  |  |  |  |
| 37 |  |  |  | char_exec |  |  |  |  |  |  |
| 38 |  |  |  |  | char_exec |  |  |  |  |  |
| 39 |  |  |  |  |  |  |  |  |  |  |
| 40 |  |  |  |  |  |  |  |  |  |  |
| 41 |  |  |  |  |  |  |  |  |  |  |
| 42 |  |  | nav_gpio |  |  |  |  |  |  |  |
| 43 |  |  |  | phase_flag |  |  |  |  |  |  |
| 44 |  |  |  | phase_flag |  |  |  |  |  |  |
| 45 |  |  |  | phase_flag |  |  |  |  |  |  |
| 46 |  |  |  |  |  |  |  |  |  |  |
| 47 |  |  | nav_gpio | pbs14 | qdss_gpio |  |  |  |  |  |
| 48 |  |  | vfr_1 |  | pbs15 | qdss_gpio |  |  |  |  |
| 49 |  |  | pa_indicator |  |  |  |  |  |  |  |
| 50 |  |  |  |  |  |  |  |  |  |  |
| 51 |  |  |  |  | pwm_2 |  |  |  |  |  |
| 52 |  |  | nav_gpio | pbs_out |  |  |  |  |  |  |
| 53 |  |  | gsm1_tx |  |  |  |  |  |  |  |
| 54 |  |  |  |  |  |  |  |  |  |  |
| 55 |  |  |  |  |  |  |  |  |  |  |
| 56 |  |  |  |  |  |  |  |  |  |  |
| 57 |  |  |  |  |  |  |  |  |  |  |
| 58 |  |  |  |  |  |  |  |  |  |  |
| 59 |  |  | ssbi_wtr1 |  |  |  |  |  |  |  |
| 60 |  |  | ssbi_wtr1 |  |  |  |  |  |  |  |
| 61 |  |  |  |  |  |  |  |  |  |  |
| 62 |  |  | pll_bypassnl |  |  |  |  |  |  |  |
| 63 |  | pll_reset |  | phase_flag | ddr_pxi0 |  |  |  |  |  |
| 64 |  | gsm0_tx |  | phase_flag | ddr_pxi0 |  |  |  |  |  |
| 65 |  |  |  |  |  |  |  |  |  |  |
| 66 |  |  |  |  |  |  |  |  |  |  |
| 67 |  |  |  |  |  |  |  |  |  |  |
| 68 |  |  |  |  |  |  |  |  |  |  |
| 69 |  | qup1 | gcc_gp2 | qdss_gpio | ddr_pxi1 |  |  |  |  |  |
| 70 |  | qup1 | gcc_gp3 | qdss_gpio | ddr_pxi1 |  |  |  |  |  |
| 71 |  | qup2 | dbg_out |  |  |  |  |  |  |  |
| 72 |  | uim2_data | qdss_cti |  | pwm_3 |  |  |  |  |  |
| 73 |  | uim2_clk |  | qdss_cti |  |  |  |  |  |  |
| 74 |  | uim2_reset |  |  | pwm_4 |  |  |  |  |  |
| 75 |  | uim2_present |  |  | pwm_5 |  |  |  |  |  |
| 76 |  | uim1_data |  |  |  |  |  |  |  |  |
| 77 |  | uim1_clk |  |  |  |  |  |  |  |  |
| 78 |  | uim1_reset |  |  |  |  |  |  |  |  |
| 79 |  | uim1_present |  |  |  |  |  |  |  |  |
| 80 |  | qup2 | dac_calib |  |  |  |  |  |  |  |
| 81 |  | mdp_vsync_out_0 | mdp_vsync_out_1 | mdp_vsync | dac_calib |  |  |  |  |  |
| 82 | JMISC 47 · SOC_GPIO_82_SE0 | qup0 | dac_calib |  | pwm_6 |  |  |  |  |  |
| 83 |  |  |  |  |  |  |  |  |  |  |
| 84 |  |  |  |  |  |  |  |  |  |  |
| 85 |  |  |  |  |  |  |  |  |  |  |
| 86 | JMISC 45 · SOC_GPIO_86_SE0 | qup0 | gcc_gp1 | atest |  |  |  |  |  |  |
| 87 |  | pbs11 | qdss_gpio |  |  |  |  |  |  |  |
| 88 |  |  |  |  |  |  |  |  |  |  |
| 89 |  | usb_phy | atest |  | pwm_7 |  |  |  |  |  |
| 90 |  | mss_lte | pbs12 | qdss_gpio |  |  |  |  |  |  |
| 91 |  | mss_lte | pbs13 | qdss_gpio |  |  |  |  |  |  |
| 92 |  |  |  |  |  |  |  |  |  |  |
| 93 |  |  |  |  |  |  |  |  |  |  |
| 94 |  |  | qdss_gpio | wlan1_adc0 |  |  |  |  |  |  |
| 95 |  | nav_gpio | gp_pdm0 | qdss_gpio | wlan1_adc1 |  |  |  |  |  |
| 96 |  | qup4 | nav_gpio | mdp_vsync | gp_pdm1 | sd_write | jitter_bist | qdss_cti | qdss_cti |  |
| 97 |  | qup4 | nav_gpio | mdp_vsync | gp_pdm2 | jitter_bist | qdss_cti | qdss_cti |  |  |
| 98 | JMISC 46 · SOC_GPIO_98 |  |  |  |  |  |  |  |  | egpio |
| 99 | JMISC 48 · SOC_GPIO_99 |  |  |  |  |  |  |  |  | egpio |
| 100 | JMISC 50 · SOC_GPIO_100 | atest |  |  |  |  |  |  |  | egpio |
| 101 | JMISC 52 · SOC_GPIO_101 | atest |  |  |  |  |  |  |  | egpio |
| 102 |  |  | phase_flag | dac_calib | ddr_pxi2 |  |  |  |  | egpio |
| 103 |  |  | phase_flag | dac_calib | ddr_pxi2 |  |  |  |  | egpio |
| 104 |  |  | phase_flag | qdss_gpio | dac_calib | ddr_pxi3 |  | pwm_8 |  | egpio |
| 105 |  |  | phase_flag | qdss_gpio | dac_calib | ddr_pxi3 |  |  |  | egpio |
| 106 |  | nav_gpio | gcc_gp3 | qdss_gpio |  |  |  |  |  | egpio |
| 107 |  | nav_gpio | gcc_gp2 | qdss_gpio |  |  |  |  |  | egpio |
| 108 |  | nav_gpio |  |  |  |  |  |  |  | egpio |
| 109 |  |  | qdss_gpio |  |  |  |  |  |  | egpio |
| 110 |  |  | qdss_gpio |  |  |  |  |  |  | egpio |
| 111 |  |  |  |  |  |  |  |  |  | egpio |
| 112 |  |  |  |  |  |  |  |  |  | egpio |
| 113 |  |  |  |  |  |  |  |  |  | egpio |
| 114 |  |  |  |  |  |  |  |  |  | egpio |
| 115 |  |  | pwm_9 |  |  |  |  |  |  | egpio |
| 116 |  |  |  |  |  |  |  |  |  | egpio |
| 117 |  |  |  |  |  |  |  |  |  | egpio |
| 118 |  |  |  |  |  |  |  |  |  | egpio |
| 119 |  |  |  |  |  |  |  |  |  | egpio |
| 120 |  |  |  |  |  |  |  |  |  | egpio |
| 121 |  |  |  |  |  |  |  |  |  | egpio |
| 122 |  |  |  |  |  |  |  |  |  | egpio |
| 123 |  |  |  |  |  |  |  |  |  | egpio |
| 124 |  |  |  |  |  |  |  |  |  | egpio |
| 125 |  |  |  |  |  |  |  |  |  | egpio |
| 126 |  |  |  |  |  |  |  |  |  | egpio |
