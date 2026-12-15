#include "HAL.h"

void HAL_initMotors(Motor motors[]);

HAL HAL_init()
{
    HAL hal;

    // Mistakenly only accounted for the 6 "face" motors
    // That cpp port looks more and more appealing every day...
    HAL_initMotors(hal.motors);
    MotorConfig config;
    config.dir = MOTOR_DIR_CW;

    // As a consequence, we need to define these separately
    config.side = MOTOR_SIDE_ACTUATOR_TOP;
    Motor_init(&hal.motor_actuator_top, &config);
    Motor_initPin(&hal.motor_actuator_top);

    config.side = MOTOR_SIDE_ACTUATOR_BOTTOM;
    Motor_init(&hal.motor_actuator_bottom, &config);
    Motor_initPin(&hal.motor_actuator_bottom);

    return hal;
}

void HAL_initMotors(Motor motors[])
{
    for (int i = 0; i < MOTOR_NUM_SIDES; ++i)
    {
        MotorConfig config = { (MotorSide)i, MOTOR_DIR_CW };
        Motor_init(&motors[i], &config);
    }
    Motor_initFacePins(motors);
}