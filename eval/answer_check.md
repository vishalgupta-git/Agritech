# Answer check

Ten answers from each model, compared claim by claim with the guide pages.
"Correct" means every statement is supported by the guide and answers the question.
The answers come from the code at commit `615788a`.

| Model | Correct | Partly correct | Wrong |
|---|---|---|---|
| `qwen3:8b` (default) | 8 | 1 | 1 |
| `phi3.5` | 4 | 4 | 2 |

Both models got the same prompt and the same retrieved pages. The prompt was tuned
with `phi3.5` on the other ten questions in `questions.json`. These ten are no longer
unseen: in an earlier round both models got top borer (question 6) wrong because
search missed its page, and the search was then fixed. Before that fix, `qwen3:8b`
had 7 correct, 1 partly correct and 2 wrong, and `phi3.5` had 4, 3 and 3.

# phi3.5

## 1. What temperature is best for sugarcane setts to germinate?

**Wrong.** The optimum is 22-23°C (page 38). "30-40°C" is not in the guide; the 12-20% gain is from soaking setts in normal water (page 44).

> 30-40°C when soaked in water for 12-18 hours improves germination by 12-20%.

## 2. How many three-budded setts per hectare should I plant in Uttar Pradesh?

**Wrong.** 25,000-40,000 is the general figure for the southern region (page 43). For Uttar Pradesh, page 45 gives 35,000 (timely) or 56,000 (late planting). That page was not retrieved.

> 25,000 to 40,000 three-budded setts per hectare.

## 3. How deep and how far apart should the pits be in the ring pit method?

**Correct.** Page 42. Leaves out the 7 ft spacing between rows.

> 1.5 to 2 ft depth
> 6 ft between pits

## 4. How much nitrogen does sugarcane need in Uttar Pradesh and when should urea be applied?

**Correct.** Page 57.

> Nitrogen requirement ranges from 150 kg/ha in Uttar Pradesh. Urea is given one-third at planting with the remaining two-thirds split at tillering & commencement of grand growth stage.

## 5. When should I hoe the field to control weeds?

**Correct.** Page 64.

> 30, 60 and 90 days after planting

## 6. How do I control top borer?

**Partly correct.** The right treatments (page 77), but the carbofuran dose is wrong: the guide says 1 kg of active ingredient, which is 33 kg of the 3 G product, not 1 kg per hectare.

> 1. Apply Carbofuran @ 1 kg/ha against third brood of pest.
> 2. Drench with Chlorentraniliprol (Coragen) at 375 ml in 1000 liters of water.
> 3. Release Teliomus sp. or Trichogramma japonicum @ 50,000 parasitized eggs per hectare every 10 days from July to October.

## 7. What should I do after harvest to get a good ratoon crop?

**Partly correct.** Starting within a week and fertilizing after stubble shaving are right (pages 83-84). But the guide says to avoid harvesting immature or over-mature cane, not to remove it during harvest, and sprinkling the heaps is about storing cut cane.

> 1. Remove immature and overmature canes during harvesting.
> 2. Initiate ratoon management practices within a week post-harvest (stubble shaving, off barring).
> 3. Frequently sprinkle water on the heaps to keep them moist.
> 4. Apply fertilizers soon after stubble shaving and cover with soil.

## 8. In which months is pyrilla most active?

**Partly correct.** July to September is right (page 3 of the pyrilla guide). The guide does not give November to February as a peak.

> July to September and November to February

## 9. What row spacing is recommended for autumn-planted sugarcane with vegetable intercrops?

**Correct.** Pages 2 and 3 of the intercropping article.

> 90 cm apart

## 10. How much irrigation water does the Soil Moisture Indicator save?

**Partly correct.** 15% is right (page 27). The guide does not tie the saving to subsurface drip; it only says the device is useful there.

> 15% saving in sugarcane cultivation through subsurface drip system usage.

# qwen3:8b

## 1. What temperature is best for sugarcane setts to germinate?

**Correct.** Page 38.

> The optimum temperature for germination ranges from 22-23oC. Temperature below 20oC reduces rate of germination and at below 10oC cane setts failed to sprout.

## 2. How many three-budded setts per hectare should I plant in Uttar Pradesh?

**Wrong.** 40,000-60,000 is the general figure for the northern region (page 43), not the Uttar Pradesh one on page 45, which was not retrieved.

> 40,000 to 60,000 three budded setts per hectare.

## 3. How deep and how far apart should the pits be in the ring pit method?

**Correct.** Page 42. Leaves out the 7 ft spacing between rows.

> The pits should be dug to a depth of 1.5 to 2 ft. The pit to pit spacing is maintained at 6 ft.

## 4. How much nitrogen does sugarcane need in Uttar Pradesh and when should urea be applied?

**Correct.** Page 57.

> 150 kg N/ha in Uttar Pradesh.
> Urea applied one-third at planting, remaining two-thirds in 2 equal splits at tillering & at the commencement of grand growth stage.

## 5. When should I hoe the field to control weeds?

**Correct.** Page 64.

> Hoe the field at 30, 60 and 90 days after planting.

## 6. How do I control top borer?

**Correct.** Page 77.

> Apply 3 G Carbofuran @ 1 Kg a. i. 33 kg against third brood of the pest.
> Drench with Chlorentraniliprol (Coragen 16.5 SC) 375 ml in 1000 liters of water.
> Release Teliomus sp. Or Trichogramma japonicum @ 50000 parasitized eggs per ha at 10 days interval usually from July to October.

## 7. What should I do after harvest to get a good ratoon crop?

**Partly correct.** The ratoon steps are right (pages 83-84), but the first two items are about handling and storing cut cane, not about the ratoon crop.

> Remove highly immature top portion of cane.
> Store harvested canes in shaded places in small heaps covered with trash and frequently sprinkled with water.
> Within a week after harvesting, start ratoon management practices like stubble shaving, off barring, gap filling etc.
> Cut stubbles just above ground level using a very sharp blade.
> Break ridges on either side using a plough to loosen the soil.
> If there are gaps more than 60 cms, fill with seedlings or cut clumps.
> Apply entire dose of phosphorous, one-third each of nitrogen and potassium soon after stubble shaving and off barring.

## 8. In which months is pyrilla most active?

**Correct.** Page 3 of the pyrilla guide.

> July to September.

## 9. What row spacing is recommended for autumn-planted sugarcane with vegetable intercrops?

**Correct.** Pages 2 and 3 of the intercropping article.

> 90 cm row spacing is recommended for autumn-planted sugarcane. Wider row spacing permits intercropping without adversely affecting the cane yield.

## 10. How much irrigation water does the Soil Moisture Indicator save?

**Correct.** Page 27 ("about 15%").

> 15% irrigation water saving.
