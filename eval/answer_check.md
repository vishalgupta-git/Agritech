# Answer check

Ten answers from each model, compared claim by claim with the guide pages.
"Correct" means every statement is supported by the guide and answers the question.

| Model | Correct | Partly correct | Wrong |
|---|---|---|---|
| `qwen3:8b` (default) | 7 | 1 | 2 |
| `phi3.5` | 4 | 3 | 3 |

Both models got the same prompt and the same retrieved pages. The prompt was tuned
with `phi3.5` on the other ten questions in `questions.json`. Each model then
answered these ten, and nothing was changed in response.

# phi3.5

## 1. What temperature is best for sugarcane setts to germinate?

**Wrong.** Page 38 gives 22-23°C, but the "below 10°C at night" part is false: below 10°C setts fail to sprout.

> 22-23°C during the sunshine phase and below 10°C at night.

## 2. How many three-budded setts per hectare should I plant in Uttar Pradesh?

**Wrong.** 40,000-60,000 is the general figure for the northern region (page 43). For Uttar Pradesh, page 45 gives 35,000 (timely) or 56,000 (late planting). That page was not retrieved.

> 40,000 to 60,000 three-budded sets per hectare.

## 3. How deep and how far apart should the pits be in the ring pit method?

**Correct.** Page 42. Leaves out the 7 ft spacing between rows.

> - Pits are dug out to a depth of 1.5 to 2 ft.
> - Pit spacing is maintained at 6 ft apart.

## 4. How much nitrogen does sugarcane need in Uttar Pradesh and when should urea be applied?

**Correct.** Page 57.

> Sugarcane needs approximately 150 kg of nitrogen per hectare in Uttar Pradesh. Urea should be applied one-third at planting with the remaining two-thirds given at tillering and when grand growth stage commences.

## 5. When should I hoe the field to control weeds?

**Correct.** Page 64.

> 30, 60 and 90 days after planting

## 6. How do I control top borer?

**Wrong.** These are the treatments for root borer and internode borer. Top borer is on page 77, which was not retrieved.

> 1. Apply Chlorpyriphos 20 EC at a rate of 5 litres per hectare over cane setts at planting time.
> 2. Drench Imidacloprid 200 SL or Quinolphos 25 E, each in specified quantities with water as directed (1000 litres for both).
> 3. Release Trichogramma chilonis eggs/parasites at a rate of 50,000 per hectare every 10 days from July to October.

## 7. What should I do after harvest to get a good ratoon crop?

**Partly correct.** Stubble shaving within a week is right (page 83). But the guide says to avoid harvesting immature or over-mature cane, not to remove it during harvest.

> 1. Remove immature and over mature canes during harvesting.
> 2. Initiate ratoon management practices within a week post-harvest, including stubble shaving with a sharp blade.
> 3. Use the RMD for harrowing, weeding, dispensing FYM, pesticides, fungicides, fertilizer, and earthing-up in one pass.

## 8. In which months is pyrilla most active?

**Partly correct.** July to September is right (page 3 of the pyrilla guide). "November-February elsewhere" is not in the guide.

> July to September in India and November-February elsewhere.

## 9. What row spacing is recommended for autumn-planted sugarcane with vegetable intercrops?

**Correct.** Pages 2 and 3 of the intercropping article.

> 90 cm apart

## 10. How much irrigation water does the Soil Moisture Indicator save?

**Partly correct.** 15% is right (page 27). The guide does not tie the saving to subsurface drip; it only says the device is useful there.

> 15% saving in sugarcane cultivation through subsurface drip system usage.

# qwen3:8b

## 1. What temperature is best for sugarcane setts to germinate?

**Correct.** Page 38.

> Optimum temperature for germination is 22-23oC. Temperature below 20oC reduces rate of germination.

## 2. How many three-budded setts per hectare should I plant in Uttar Pradesh?

**Wrong.** Same error as `phi3.5`: the general northern figure (page 43), not the Uttar Pradesh one on page 45, which was not retrieved.

> 40,000 to 60,000 three budded setts per hectares.

## 3. How deep and how far apart should the pits be in the ring pit method?

**Correct.** Page 42. Leaves out the 7 ft spacing between rows.

> The pits should be dug to a depth of 1.5 to 2 ft. The pits should be spaced 6 ft apart.

## 4. How much nitrogen does sugarcane need in Uttar Pradesh and when should urea be applied?

**Correct.** Page 57.

> 150 kg/ha
> one-third at planting
> two-thirds in 2 equal splits at tillering & at the commencement of grand growth stage

## 5. When should I hoe the field to control weeds?

**Correct.** Page 64.

> Hoe the field at 30, 60 and 90 days after planting.

## 6. How do I control top borer?

**Wrong.** Same error as `phi3.5`: treatments for root borer and internode borer. The top borer page (77) was not retrieved.

> Apply Chlorpyriphos 20 EC @ 5 litre per ha over cane setts at the time of planting.
> Drench Imidacloprid 200 SL @ 100 g a.i. (450 ml) per ha in 1600 litres of water or Quinolphos 25 E (6 litre) or Chlorpyriphos 20 EC @ 1.5 kg a.i. (7.5 litre) per ha in 1000 litres of water during mid of August.
> Release Trichogramma chilonis @ 50000 parasitized eggs per ha at 10 days intervals during July to October and larval parasite Cotesia plevips 500 gravid females per ha at 7 days interval during March to April.

## 7. What should I do after harvest to get a good ratoon crop?

**Partly correct.** The ratoon steps are right (pages 83-85), but the first three items are about storing cut cane, not about the ratoon crop.

> Remove highly immature top portion of cane.
> Select varieties less prone to post harvest deterioration.
> Store harvested canes in shaded places in small heaps covered with trash and frequently sprinkled with water.
> Initiate ratoon management practices within a week after harvesting the plant crop.
> Perform stubble shaving using a very sharp blade.
> Continue irrigation, weeding and earthing-up as done for plant crops.
> Use Ratoon management device (RMD) for stubble shaving, sub-soiler, ridge making, harrowing, weeding, dispensing FYM, pesticides, fungicides, fertilizer and earthing-up in a single pass.

## 8. In which months is pyrilla most active?

**Correct.** Page 3 of the pyrilla guide.

> July to September.

## 9. What row spacing is recommended for autumn-planted sugarcane with vegetable intercrops?

**Correct.** Pages 2 and 3 of the intercropping article.

> The optimum row spacing recommended for autumn planted sugarcane is 90 cm. Wider row spacing permits intercropping without adversely affecting the cane yield.

## 10. How much irrigation water does the Soil Moisture Indicator save?

**Correct.** Page 27 ("about 15%").

> 15% irrigation water saving.
