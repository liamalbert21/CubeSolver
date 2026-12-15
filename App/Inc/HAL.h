#ifndef HAL_H
#define HAL_H

#include "Motor.h"

typedef struct
{
    Motor motors[MOTOR_NUM_SIDES];
    Motor motor_actuator_bottom, motor_actuator_top;
} HAL;

HAL HAL_init();

#endif